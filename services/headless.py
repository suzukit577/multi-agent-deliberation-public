"""Drive DiscussionRunner to completion without interactive input."""

from collections.abc import Callable
from typing import Any

from deliberation.state import AgentState
from services.discussion_models import NodeExecution, RunRequest
from services.discussion_runner import DiscussionRunner

ExecutionHandler = Callable[[NodeExecution], None]


def run_to_completion(
    runner: DiscussionRunner,
    request: RunRequest,
    on_execution: ExecutionHandler | None = None,
) -> tuple[AgentState, list[dict[str, Any]]]:
    """Approve the brief and recommendation automatically and complete the deliberation."""
    messages: list[dict[str, Any]] = []
    execution = runner.start(request)
    _record(execution, messages, on_execution)

    # Bound execution to prevent routing loops while allowing automatic follow-up research.
    max_steps = 32
    for _ in range(max_steps):
        snapshot = runner.snapshot(execution.thread_id)
        if not snapshot or not snapshot.state:
            raise RuntimeError("Could not retrieve the current state.")
        if snapshot.complete:
            return snapshot.state, messages
        if snapshot.waiting_for_input:
            # Approve the brief and final recommendation unchanged so CLI runs need no user input.
            if snapshot.next_node == "brief_review":
                value = snapshot.interrupt_value if isinstance(snapshot.interrupt_value, dict) else {}
                runner.resume_brief(snapshot, value.get("brief", {}))
            elif snapshot.next_node == "decision_review":
                runner.resume_decision(snapshot, "accept", "", [])
            else:
                raise RuntimeError(f"Unsupported interrupt node: {snapshot.next_node}")
            continue
        execution = runner.execute_next(snapshot)
        _record(execution, messages, on_execution)
    raise RuntimeError("The run stopped because it exceeded the expected number of steps.")


def _record(
    execution: NodeExecution,
    messages: list[dict[str, Any]],
    on_execution: ExecutionHandler | None,
) -> None:
    """Append a node result to history and notify the optional progress callback."""
    messages.append(execution.to_message())
    if on_execution:
        on_execution(execution)
