"""Run deliberations through LangGraph independently of the UI."""

from time import perf_counter
from typing import Any, cast
from uuid import uuid4

from langgraph.types import Command

from deliberation.roles import normalize_perspectives
from deliberation.state import AgentState, build_initial_state, snapshot_has_interrupt, snapshot_interrupt_value
from services.deliberation_context import PROMPT_BUILDERS, content_for, graph_config, latest_metrics, prepare_node
from services.discussion_models import (
    STRUCTURED_NODES,
    AgentRole,
    DeltaHandler,
    DiscussionExecutionError,
    DiscussionInputError,
    DiscussionSnapshot,
    NodeExecution,
    PreparedNode,
    RunRequest,
)
from settings import settings
from utils.llm_metrics import content_to_text
from utils.output_guard import clean_text, normalize_items


class DiscussionRunner:
    """Advance a compiled graph one node at a time without depending on the UI."""

    def __init__(self, graph):
        """Accept a compiled graph with checkpoint storage."""
        self._graph = graph

    @staticmethod
    def new_thread_id() -> str:
        """Generate a unique thread ID to isolate checkpoints."""
        return str(uuid4())

    def snapshot(self, thread_id: str | None) -> DiscussionSnapshot | None:
        """Return state, upcoming nodes and the interrupt value for a thread."""
        if not thread_id:
            return None
        raw = self._graph.get_state({"configurable": {"thread_id": thread_id}})
        state = cast(AgentState, raw.values) if raw.values else None
        next_node = raw.next[0] if raw.next else None
        interrupt_value = snapshot_interrupt_value(raw) if snapshot_has_interrupt(raw) else None
        return DiscussionSnapshot(thread_id, state, next_node, interrupt_value)

    def delete_thread(self, thread_id: str | None) -> None:
        """Explicitly remove checkpoints no longer needed from storage."""
        if not thread_id:
            return
        checkpointer = getattr(self._graph, "checkpointer", None)
        delete = getattr(checkpointer, "delete_thread", None)
        if callable(delete):
            delete(thread_id)

    def close(self) -> None:
        """Close the database connection owned by the persistent checkpointer."""
        checkpointer = getattr(self._graph, "checkpointer", None)
        connection = getattr(checkpointer, "conn", None)
        close = getattr(connection, "close", None)
        if callable(close):
            close()

    def prepare_start(self, request: RunRequest, thread_id: str | None = None) -> PreparedNode:
        """Prepare fresh state and a Facilitator prompt without invoking the model."""
        thread_id = thread_id or self.new_thread_id()
        state = build_initial_state(
            request.question,
            context=request.context,
            constraints=request.constraints,
            stakeholders=request.stakeholders,
            run_profile=request.run_profile,
            model=request.model,
            reasoning_effort=request.reasoning_effort,
            web_search_enabled=request.web_search_enabled,
        )
        return prepare_node(thread_id, "facilitator_brief", state, state)

    def prepare_next(self, snapshot: DiscussionSnapshot) -> PreparedNode:
        """Prepare the next regular node and its prompt from the current snapshot."""
        if snapshot.waiting_for_input:
            raise ValueError("This discussion is waiting for input. Call the appropriate resume_*() method first.")
        if not snapshot.state or snapshot.next_node not in PROMPT_BUILDERS:
            raise ValueError("There is no next node to run.")
        return prepare_node(snapshot.thread_id, cast(AgentRole, snapshot.next_node), snapshot.state, None)

    def execute(self, prepared: PreparedNode, on_delta: DeltaHandler | None = None) -> NodeExecution:
        """Execute a prepared node and return state, output and metrics."""
        config = graph_config(prepared.thread_id)
        fragments: list[str] = []
        reviewer_fragments: dict[str, list[str]] = {}
        started = perf_counter()
        try:
            for chunk, metadata in self._graph.stream(prepared.graph_input, config, stream_mode="messages"):
                # Resume may also emit events for later nodes. Select only the node being displayed.
                if metadata.get("langgraph_node") != prepared.role:
                    continue
                if text := content_to_text(chunk.content):
                    reviewer_id = self._reviewer_id(metadata) if prepared.role == "review_panel" else ""
                    if reviewer_id:
                        bucket = reviewer_fragments.setdefault(reviewer_id, [])
                        if on_delta and not bucket:
                            on_delta(f"\n[{reviewer_id}]\n")
                        bucket.append(text)
                    else:
                        fragments.append(text)
                    if on_delta:
                        on_delta(text)
        except Exception as exc:
            raise DiscussionExecutionError(prepared.role, exc) from exc

        elapsed = perf_counter() - started
        # Read post-execution state from a fresh checkpoint snapshot.
        snapshot = self.snapshot(prepared.thread_id)
        if not snapshot or not snapshot.state:
            raise DiscussionExecutionError(prepared.role, RuntimeError("Could not retrieve the state after execution."))
        return NodeExecution(
            thread_id=prepared.thread_id,
            role=prepared.role,
            round_number=prepared.round_number,
            state=snapshot.state,
            content=content_for(prepared.role, snapshot.state),
            input_prompt=prepared.input_prompt,
            elapsed=elapsed,
            metrics=latest_metrics(snapshot.state, prepared.role),
            raw_output=(self._raw_output(fragments, reviewer_fragments) if prepared.role in STRUCTURED_NODES else ""),
        )

    def start(self, request: RunRequest, on_delta: DeltaHandler | None = None) -> NodeExecution:
        """Prepare a new discussion and generate its Decision Brief in one call."""
        return self.execute(self.prepare_start(request), on_delta)

    def execute_next(self, snapshot: DiscussionSnapshot, on_delta: DeltaHandler | None = None) -> NodeExecution:
        """Execute one regular node paused at a pre-execution interrupt."""
        return self.execute(self.prepare_next(snapshot), on_delta)

    def resume_brief(self, snapshot: DiscussionSnapshot, brief: dict[str, Any]) -> DiscussionSnapshot:
        """Resume with the edited brief and pause before the first execution node."""
        self._require_interrupt(snapshot, "brief_review")
        interrupt_value = snapshot.interrupt_value if isinstance(snapshot.interrupt_value, dict) else {}
        original = interrupt_value.get("brief", {}) if isinstance(interrupt_value.get("brief"), dict) else {}
        normalized: dict[str, Any] = {}
        for key in ("decision_statement", "scope", "desired_output", "success_state"):
            normalized[key] = clean_text(brief.get(key), settings.max_brief_chars) or clean_text(
                original.get(key), settings.max_brief_chars
            )
        for key in ("decision_criteria", "constraints", "research_questions"):
            normalized[key] = normalize_items(
                brief.get(key), settings.max_brief_items, settings.max_brief_item_chars
            ) or normalize_items(original.get(key), settings.max_brief_items, settings.max_brief_item_chars)
        reviewer_count = int((snapshot.state or {}).get("reviewer_count", 2))
        normalized["selected_perspectives"] = normalize_perspectives(
            list(brief.get("selected_perspectives", [])), reviewer_count
        )
        self._resume(snapshot, normalized)
        return self._snapshot_after_resume(snapshot, "the Decision Brief review")

    def resume_decision(
        self,
        snapshot: DiscussionSnapshot,
        action: str,
        feedback: str,
        target_issue_ids: list[str] | None = None,
    ) -> DiscussionSnapshot:
        """Resume final review with approval or a request for further deliberation."""
        self._require_interrupt(snapshot, "decision_review")
        normalized_action = "continue" if action == "continue" else "accept"
        interrupt_value = snapshot.interrupt_value if isinstance(snapshot.interrupt_value, dict) else {}
        if normalized_action == "continue" and not interrupt_value.get("can_continue", False):
            raise DiscussionInputError("This discussion has reached its limit on extra rounds.")
        normalized_feedback = clean_text(feedback, settings.max_feedback_length)
        if normalized_action == "continue" and not normalized_feedback:
            raise DiscussionInputError("Enter instructions for the next round.")
        requested_targets = normalize_items(target_issue_ids or [], settings.max_tracked_issues, 32)
        open_issue_ids = {
            str(item.get("id", ""))
            for item in (snapshot.state or {}).get("issue_ledger", [])
            if item.get("status") == "open"
        }
        # Reject resolved or unknown issues at the boundary to protect references in downstream agents.
        if normalized_action == "continue" and any(item not in open_issue_ids for item in requested_targets):
            raise DiscussionInputError("Choose only open issues for the next round.")
        self._resume(
            snapshot,
            {
                "action": normalized_action,
                "feedback": normalized_feedback,
                "target_issue_ids": requested_targets if normalized_action == "continue" else [],
            },
        )
        return self._snapshot_after_resume(snapshot, "the final review")

    def _resume(self, snapshot: DiscussionSnapshot, value: Any) -> None:
        """Resume a lightweight interrupt node and advance to the next pause."""
        try:
            list(
                self._graph.stream(
                    Command(resume=value),
                    graph_config(snapshot.thread_id),
                    stream_mode="messages",
                )
            )
        except Exception as exc:
            raise DiscussionExecutionError(snapshot.next_node or "interrupt", exc) from exc

    def _snapshot_after_resume(self, previous: DiscussionSnapshot, operation: str) -> DiscussionSnapshot:
        """Read the resumed snapshot and raise an execution error for a missing checkpoint."""
        resumed = self.snapshot(previous.thread_id)
        if resumed is None:
            raise RuntimeError(f"Could not retrieve the state after {operation}.")
        return resumed

    @staticmethod
    def _require_interrupt(snapshot: DiscussionSnapshot, expected_node: str) -> None:
        """Verify the expected interrupt before resuming."""
        if snapshot.next_node != expected_node or not snapshot.waiting_for_input:
            raise ValueError(f"The discussion is not waiting for input at {expected_node}.")

    @staticmethod
    def _reviewer_id(metadata: dict[str, Any]) -> str:
        """Extract the concurrent reviewer's perspective ID from LangChain tags."""
        for tag in metadata.get("tags", []):
            if isinstance(tag, str) and tag.startswith("reviewer:"):
                return tag.partition(":")[2]
        return ""

    @staticmethod
    def _raw_output(fragments: list[str], reviewer_fragments: dict[str, list[str]]) -> str:
        """Build an output log for a regular node or structured responses by perspective."""
        if not reviewer_fragments:
            return "".join(fragments)
        sections = [f"[{reviewer_id}]\n{''.join(parts)}" for reviewer_id, parts in reviewer_fragments.items()]
        return "\n\n".join(sections)
