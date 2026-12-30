"""Advance one discussion through LangGraph and update its session."""

import logging

from backend.session import DiscussionSession, InvalidDiscussionStateError, SessionStatus
from services.discussion_models import (
    STRUCTURED_NODES,
    DiscussionExecutionError,
    DiscussionSnapshot,
    PreparedNode,
)
from services.discussion_runner import DiscussionRunner

logger = logging.getLogger(__name__)


class DiscussionWorker:
    """Run agents and transition state independently of HTTP session management."""

    def __init__(self, runner: DiscussionRunner):
        """Keep a reference to the shared LangGraph runner."""
        self._runner = runner

    def start(self, session: DiscussionSession) -> None:
        """Prepare the Facilitator and start automatic execution."""
        try:
            # Separate preparation from execution so SSE can deliver the prompt first.
            prepared = self._runner.prepare_start(session.request, session.id)
            with session.lock:
                session.state = prepared.state_before
                session.next_node = prepared.role
                session.status = "running"
            if self.stop_if_requested(session):
                return
            self._execute(session, prepared)
            self.drive(session)
        except (
            Exception
        ) as exc:  # Catch exceptions at the worker boundary to keep internal details out of HTTP responses.
            self._fail(session, exc)

    def drive(self, session: DiscussionSession) -> None:
        """Advance through ordinary nodes until the next interrupt or completion."""
        try:
            while True:
                # Check stop requests between nodes because synchronous model calls cannot be interrupted.
                if self.stop_if_requested(session):
                    return
                snapshot = self._runner.snapshot(session.id)
                if snapshot is None or snapshot.state is None:
                    raise RuntimeError("Could not retrieve the discussion state.")
                self.store_snapshot(session, snapshot)
                if snapshot.complete:
                    with session.lock:
                        session.status = "complete"
                    # Clients fetch snapshots after events. Avoid copying the full state into event history.
                    session.publish("discussion.completed")
                    return
                if snapshot.waiting_for_input:
                    # Release the worker while waiting for input. An HTTP resume request submits a new task.
                    self._wait_for_input(session, snapshot)
                    return
                self._execute(session, self._runner.prepare_next(snapshot))
        except Exception as exc:  # Always translate background failures into a state the client can display.
            self._fail(session, exc)

    def require_snapshot(self, session: DiscussionSession, expected_node: str) -> DiscussionSnapshot:
        """Verify that the current LangGraph snapshot contains the expected interrupt and return it."""
        snapshot = self._runner.snapshot(session.id)
        if snapshot is None or snapshot.next_node != expected_node or not snapshot.waiting_for_input:
            raise InvalidDiscussionStateError(f"The discussion is not waiting for input at {expected_node}.")
        return snapshot

    @staticmethod
    def store_snapshot(session: DiscussionSession, snapshot: DiscussionSnapshot) -> None:
        """Copy the runner snapshot into the session view used for reconnection."""
        with session.lock:
            session.state = snapshot.state
            session.next_node = snapshot.next_node
            session.interrupt_value = snapshot.interrupt_value

    @staticmethod
    def stop_if_requested(session: DiscussionSession) -> bool:
        """Finalize a cooperative stop request and report whether execution stopped."""
        with session.lock:
            if not session.stop_requested:
                return False
            session.status = "stopped"
            session.active_role = None
        session.publish("discussion.stopped")
        return True

    def _execute(self, session: DiscussionSession, prepared: PreparedNode) -> None:
        """Run an agent and emit events for token deltas and the completed message."""
        with session.lock:
            session.status = "running"
            session.active_role = prepared.role
            session.active_round = prepared.round_number
            session.active_prompt = prepared.input_prompt
            session.active_output = ""
        session.publish(
            "agent.started",
            {
                "role": prepared.role,
                "round": prepared.round_number,
                "input_prompt": prepared.input_prompt,
                "structured": prepared.role in STRUCTURED_NODES,
            },
        )

        def on_delta(delta: str) -> None:
            """Keep the full text for restoring the view and send only deltas over the wire."""
            with session.lock:
                session.active_output += delta
            # Persist only completed messages to avoid a disk write for every token.
            session.publish("agent.delta", {"role": prepared.role, "delta": delta}, persist=False)

        execution = self._runner.execute(prepared, on_delta)
        message = execution.to_message()
        with session.lock:
            # Clear the active message after moving it to history to avoid duplicates on reconnect.
            session.messages.append(message)
            session.state = execution.state
            session.active_role = None
            session.active_prompt = {}
            session.active_output = ""
        # Send only the role and round on completion. Clients fetch messages and state via GET.
        session.publish("agent.completed", {"role": prepared.role, "round": prepared.round_number})

    @staticmethod
    def _wait_for_input(session: DiscussionSession, snapshot: DiscussionSnapshot) -> None:
        """Convert a LangGraph interrupt into an input request for the React client."""
        if snapshot.next_node == "brief_review":
            status: SessionStatus = "waiting_brief"
            data = snapshot.interrupt_value or {"kind": "brief"}
        elif snapshot.next_node == "decision_review":
            status = "waiting_decision"
            data = snapshot.interrupt_value or {"kind": "decision", "can_continue": False}
        else:
            raise RuntimeError(f"Unsupported interrupt node: {snapshot.next_node}")
        with session.lock:
            session.status = status
        session.publish("input.required", {"kind": data.get("kind", "input")})

    @staticmethod
    def _fail(session: DiscussionSession, exc: Exception) -> None:
        """Log the exception internally and expose only a standard error to the browser."""
        # Use fixed public messages to keep provider request details and credentials out of HTTP responses.
        public_message = (
            exc.public_message
            if isinstance(exc, DiscussionExecutionError)
            else "The discussion failed. Check the server logs for details."
        )
        logger.exception("Discussion worker failed: id=%s", session.id, exc_info=exc)
        with session.lock:
            session.status = "failed"
            session.error = public_message
            session.active_role = None
        session.publish("discussion.failed", {"message": public_message})
