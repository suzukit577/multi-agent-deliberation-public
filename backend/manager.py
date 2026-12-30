"""Manage discussion creation, input and retention."""

import logging
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import RLock
from typing import Any

import backend.session as session_contracts
from backend.interventions import InterventionHandler
from backend.schemas import DiscussionCreate, InterventionCreate
from backend.session_store import SessionStore, create_sqlite_checkpointer
from backend.state_views import DiscussionStateView
from backend.view_models import AgentMessageView, DiscussionView, InterventionView, MetricsSummaryView
from backend.worker import DiscussionWorker
from deliberation.config import normalize_run_profile
from deliberation.workflow import build_graph
from llm.model_config import normalize_reasoning_effort
from llm.openai_client import setup_error
from services.discussion_models import RunRequest
from services.discussion_runner import DiscussionRunner
from settings import settings
from utils.decision_artifacts import summarize_metrics

logger = logging.getLogger(__name__)


class DiscussionManager:
    """Own discussion sessions and run model calls outside HTTP request threads."""

    def __init__(
        self,
        runner: DiscussionRunner | None = None,
        max_workers: int = 4,
        session_store: SessionStore | None = None,
    ):
        """Initialize the runner, bounded worker pool and optional session storage."""
        if runner is None:
            checkpointer = create_sqlite_checkpointer(settings.database_path)
            runner = DiscussionRunner(build_graph(checkpointer))
            session_store = session_store or SessionStore(settings.database_path)
        self._runner = runner
        self._session_store = session_store
        self._worker = DiscussionWorker(self._runner)
        self._sessions = self._restore_sessions()
        self._sessions_lock = RLock()
        self._shutdown_started = False
        self._resources_closed = False
        # Limit concurrent calls to control queue growth and pressure on OpenAI rate limits.
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="multi-agent-deliberation")
        self._interventions = InterventionHandler(
            self._runner,
            self._worker,
            self._executor,
            self._get,
            self.view,
        )

    def create(self, payload: DiscussionCreate) -> DiscussionView:
        """Validate settings and launch a background run starting with the Facilitator."""
        if error := setup_error():
            raise session_contracts.DiscussionConfigurationError(error)
        model = payload.model.strip() or settings.openai_model
        if not model or any(character.isspace() for character in model):
            raise session_contracts.DiscussionConfigurationError("Enter a valid model ID.")
        request = RunRequest(
            question=payload.question,
            context=payload.context,
            constraints=payload.constraints,
            stakeholders=payload.stakeholders,
            run_profile=normalize_run_profile(payload.run_profile),
            model=model,
            reasoning_effort=normalize_reasoning_effort(payload.reasoning_effort),
            web_search_enabled=payload.web_search_enabled,
        )
        session_id = self._runner.new_thread_id()
        session = session_contracts.DiscussionSession(
            id=session_id,
            request=request,
            on_change=self._persist_session,
        )
        with self._sessions_lock:
            self._prune_sessions_locked()
            if len(self._sessions) >= session_contracts.MAX_RETAINED_SESSIONS:
                # Reject new sessions at capacity when all are active to bound memory and queued model calls.
                raise session_contracts.DiscussionConfigurationError(
                    "The limit on active discussions has been reached. Try again after one finishes."
                )
            self._sessions[session_id] = session
        session.publish("discussion.created", {"discussion_id": session_id})
        self._executor.submit(self._worker.start, session)
        return self.view(session_id)

    def view(self, session_id: str) -> DiscussionView:
        """Copy the current session into an API response."""
        session = self._get(session_id)
        with session.lock:
            metrics = summarize_metrics((session.state or {}).get("agent_metrics", {}))
            return DiscussionView(
                id=session.id,
                status=session.status,
                # Project internal state onto public views to keep incidental fields out of OpenAPI and the UI.
                state=DiscussionStateView.model_validate(session.state) if session.state else None,
                messages=[AgentMessageView.model_validate(item) for item in session.messages],
                # Revalidate mutable internal dictionaries before exposing audit records through the API.
                interventions=[InterventionView.model_validate(item) for item in session.interventions],
                next_node=session.next_node,
                interrupt_value=session.interrupt_value,
                active_role=session.active_role,
                active_round=session.active_round,
                active_prompt=dict(session.active_prompt),
                active_output=session.active_output,
                event_cursor=session.sequence,
                error=session.error,
                metrics_summary=MetricsSummaryView.model_validate(metrics),
            )

    def create_intervention(self, session_id: str, payload: InterventionCreate) -> DiscussionView:
        """Pass a typed intervention to its handler and return the updated snapshot."""
        return self._interventions.create(session_id, payload)

    def shutdown(self) -> None:
        """Request cooperative worker shutdown and close idle persistence resources."""
        if not self._shutdown_started:
            self._shutdown_started = True
            with self._sessions_lock:
                sessions = list(self._sessions.values())
            for session in sessions:
                with session.lock:
                    if session.status in {"starting", "running", "stopping"}:
                        # A synchronous provider call must finish. Set the flag to stop before the next node.
                        session.stop_requested = True
                        session.status = "stopping"
            # Queued tasks must also check for a stop so they cannot remain persisted as stopping.
            self._executor.shutdown(wait=False, cancel_futures=False)
        self._close_idle_resources()

    def delete(self, session_id: str) -> None:
        """Remove a finished session and its LangGraph checkpoints."""
        session = self._get(session_id)
        with session.lock:
            if session.status not in session_contracts.TERMINAL_STATUSES:
                raise session_contracts.InvalidDiscussionStateError("Stop the discussion before deleting it.")
        with self._sessions_lock:
            self._sessions.pop(session_id, None)
        if self._session_store:
            self._session_store.delete(session_id)
        self._runner.delete_thread(session_id)

    def events_after(self, session_id: str, cursor: int) -> tuple[list[dict[str, Any]], bool]:
        """Return newer events and indicate whether the stream can end."""
        session = self._get(session_id)
        with session.lock:
            events = [event for event in session.events if int(event["id"]) > cursor]
            return events, session.status in session_contracts.TERMINAL_STATUSES

    def _get(self, session_id: str) -> session_contracts.DiscussionSession:
        """Look up a session or raise the dedicated exception for an unknown ID."""
        with self._sessions_lock:
            session = self._sessions.get(session_id)
        if session is None:
            raise session_contracts.DiscussionNotFoundError(session_id)
        return session

    def _prune_sessions_locked(self) -> None:
        """At capacity, evict the oldest finished sessions to make room for a new one."""
        if len(self._sessions) < session_contracts.MAX_RETAINED_SESSIONS:
            return
        terminal = sorted(
            (session for session in self._sessions.values() if session.status in session_contracts.TERMINAL_STATUSES),
            key=lambda session: session.updated_at,
        )
        for session in terminal[: max(1, len(self._sessions) - session_contracts.MAX_RETAINED_SESSIONS + 1)]:
            self._sessions.pop(session.id, None)
            if self._session_store:
                self._session_store.delete(session.id)
            self._runner.delete_thread(session.id)

    def _restore_sessions(self) -> dict[str, session_contracts.DiscussionSession]:
        """Load the most recent sessions up to the retention limit and restore change callbacks."""
        if self._session_store is None:
            return {}
        restored = self._session_store.load()
        stale = restored[: -session_contracts.MAX_RETAINED_SESSIONS]
        for session in stale:
            # Remove unreachable checkpoints even if manual changes caused the limit to be exceeded.
            self._session_store.delete(session.id)
            self._runner.delete_thread(session.id)
        sessions = restored[-session_contracts.MAX_RETAINED_SESSIONS :]
        for session in sessions:
            session.on_change = self._persist_session
        return {session.id: session for session in sessions}

    def _persist_session(self, session: session_contracts.DiscussionSession) -> None:
        """Save snapshots at state boundaries and let model calls continue if persistence fails."""
        try:
            if self._session_store:
                self._session_store.save(session)
        except (OSError, sqlite3.Error, TypeError, ValueError):
            # Log persistence failures after provider calls and retain the completed results.
            logger.exception("Discussion session could not be persisted: id=%s", session.id)
        finally:
            # Release persistent resources safely when the last worker finishes after shutdown.
            if self._shutdown_started:
                self._close_idle_resources()

    def _close_idle_resources(self) -> None:
        """Close SQLite connections only when no background tasks remain."""
        with self._sessions_lock:
            if self._resources_closed:
                return
            has_active_session = any(
                session.status in {"starting", "running", "stopping"} for session in self._sessions.values()
            )
            if has_active_session:
                # Defer closing connections during provider calls to avoid racing with checkpoint writes.
                return
            # Close once even when several workers finish at the same time.
            self._resources_closed = True
        if self._session_store:
            self._session_store.close()
        close_runner = getattr(self._runner, "close", None)
        if callable(close_runner):
            close_runner()
