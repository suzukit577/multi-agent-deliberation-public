"""Validate checkpoint interventions and update the discussion state and audit trail."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from backend.schemas import (
    BriefInterventionCreate,
    BriefSubmission,
    DecisionInterventionCreate,
    DecisionSubmission,
    InterventionCreate,
    InterventionType,
    StopInterventionCreate,
)
from backend.session import (
    TERMINAL_STATUSES,
    DiscussionSession,
    InvalidDiscussionStateError,
    SessionStatus,
)
from backend.view_models import DiscussionView
from backend.worker import DiscussionWorker
from services.discussion_runner import DiscussionRunner

SessionGetter = Callable[[str], DiscussionSession]
ViewGetter = Callable[[str], DiscussionView]


class InterventionHandler:
    """Translate typed interventions into LangGraph resumption or cooperative stopping."""

    def __init__(
        self,
        runner: DiscussionRunner,
        worker: DiscussionWorker,
        executor: ThreadPoolExecutor,
        get_session: SessionGetter,
        get_view: ViewGetter,
    ) -> None:
        """Keep references to the shared runner, workers and sessions used for transitions."""
        self._runner = runner
        self._worker = worker
        self._executor = executor
        self._get_session = get_session
        self._get_view = get_view

    def create(self, session_id: str, payload: InterventionCreate) -> DiscussionView:
        """Dispatch an intervention to its state transition and return the updated snapshot."""
        if isinstance(payload, BriefInterventionCreate):
            return self._submit_brief(session_id, payload.brief)
        if isinstance(payload, DecisionInterventionCreate):
            decision = DecisionSubmission(
                action=payload.action,
                feedback=payload.feedback,
                target_issue_ids=payload.target_issue_ids,
            )
            return self._submit_decision(session_id, decision)
        if isinstance(payload, StopInterventionCreate):
            return self._request_stop(session_id)
        raise InvalidDiscussionStateError("Unsupported intervention type.")

    def _submit_brief(self, session_id: str, brief: BriefSubmission) -> DiscussionView:
        """Resume a discussion awaiting brief review with the edited Decision Brief."""
        session = self._begin_resume(session_id, "waiting_brief")
        try:
            snapshot = self._worker.require_snapshot(session, "brief_review")
            resumed = self._runner.resume_brief(snapshot, brief.model_dump())
        except Exception:
            self._restore_waiting(session, "waiting_brief")
            raise
        self._worker.store_snapshot(session, resumed)
        intervention = self._record(session, "brief_submission", {"brief": brief.model_dump()})
        self._publish_and_drive(session, intervention)
        return self._get_view(session_id)

    def _submit_decision(self, session_id: str, payload: DecisionSubmission) -> DiscussionView:
        """Save approval or a request for further deliberation at final review and resume."""
        session = self._begin_resume(session_id, "waiting_decision")
        try:
            snapshot = self._worker.require_snapshot(session, "decision_review")
            resumed = self._runner.resume_decision(
                snapshot,
                payload.action,
                payload.feedback,
                payload.target_issue_ids,
            )
        except Exception:
            self._restore_waiting(session, "waiting_decision")
            raise
        self._worker.store_snapshot(session, resumed)
        intervention = self._record(
            session,
            "decision_submission",
            {
                "action": payload.action,
                "feedback": payload.feedback.strip(),
                "target_issue_ids": payload.target_issue_ids,
            },
        )
        self._publish_and_drive(session, intervention)
        return self._get_view(session_id)

    def _request_stop(self, session_id: str) -> DiscussionView:
        """Stop after the current node finishes or immediately while awaiting input."""
        session = self._get_session(session_id)
        with session.lock:
            if session.status in TERMINAL_STATUSES:
                raise InvalidDiscussionStateError("This discussion has already ended. It can no longer be stopped.")
            session.stop_requested = True
            # No worker is running while waiting for input, so the session can end immediately.
            stopped_immediately = session.status in {"waiting_brief", "waiting_decision"}
            session.status = "stopped" if stopped_immediately else "stopping"
            if stopped_immediately:
                session.active_role = None
            intervention = self._record(session, "stop_request", {})
        # Synchronous model calls cannot be interrupted. Stop before the next node.
        session.publish(
            "discussion.stopped" if stopped_immediately else "discussion.stopping",
            {"intervention_id": intervention["id"]},
        )
        return self._get_view(session_id)

    def _begin_resume(self, session_id: str, expected_status: SessionStatus) -> DiscussionSession:
        """Validate the waiting state and mark resumption before processing to prevent duplicate submissions."""
        session = self._get_session(session_id)
        with session.lock:
            if session.status != expected_status:
                raise InvalidDiscussionStateError("This discussion is not waiting for that type of input.")
            session.status = "running"
        # Persist the transition so a shutdown during resumption cannot look like a pending checkpoint.
        session.publish("discussion.resuming")
        return session

    @staticmethod
    def _restore_waiting(session: DiscussionSession, status: SessionStatus) -> None:
        """Restore the waiting state after a failed resume so the same input can be submitted again."""
        with session.lock:
            session.status = status
        session.publish("input.required", {"kind": "brief" if status == "waiting_brief" else "decision"})

    @staticmethod
    def _record(
        session: DiscussionSession,
        kind: InterventionType,
        data: dict[str, Any],
    ) -> dict[str, Any]:
        """Append the accepted intervention with a unique ID and UTC timestamp."""
        record = {
            "id": str(uuid4()),
            "type": kind,
            "created_at": datetime.now(UTC),
            "data": data,
        }
        with session.lock:
            session.interventions.append(record)
        return record

    def _publish_and_drive(self, session: DiscussionSession, intervention: dict[str, Any]) -> None:
        """Announce acceptance and queue subsequent agents in the bounded worker pool."""
        session.publish("intervention.created", {"id": intervention["id"], "type": intervention["type"]})
        self._executor.submit(self._worker.drive, session)
