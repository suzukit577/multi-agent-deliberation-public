"""Define execution data shared by the runner, API, CLI and UI."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal

from deliberation.state import AgentState
from llm.model_config import ReasoningEffort, normalize_reasoning_effort, reasoning_effort_for_model
from settings import settings

DeltaHandler = Callable[[str], None]
AgentRole = Literal[
    "facilitator_brief",
    "researcher",
    "strategist",
    "strategist_response",
    "review_panel",
    "challenger",
    "facilitator_synthesis",
    "decision_editor",
]
STRUCTURED_NODES: frozenset[AgentRole] = frozenset({
    "facilitator_brief",
    "strategist",
    "strategist_response",
    "review_panel",
    "challenger",
    "facilitator_synthesis",
    "decision_editor",
})


@dataclass(frozen=True, slots=True)
class RunRequest:
    """Input and OpenAI settings fixed for a new deliberation."""

    question: str
    context: str
    constraints: list[str]
    stakeholders: list[str]
    run_profile: str
    model: str
    reasoning_effort: ReasoningEffort = field(
        default_factory=lambda: normalize_reasoning_effort(settings.openai_reasoning_effort)
    )
    web_search_enabled: bool = True

    def __post_init__(self) -> None:
        """Resolve a supported reasoning effort and pass the same value to every agent."""
        # The Researcher calls the SDK directly. Normalize settings before adapters can diverge.
        resolved = reasoning_effort_for_model(self.model, self.reasoning_effort)
        object.__setattr__(self, "reasoning_effort", resolved)


@dataclass(frozen=True, slots=True)
class DiscussionSnapshot:
    """Read-only view of a LangGraph snapshot for the API and CLI."""

    thread_id: str
    state: AgentState | None
    next_node: str | None
    interrupt_value: Any = None

    @property
    def waiting_for_input(self) -> bool:
        """Check whether an interrupt awaits user input."""
        return self.interrupt_value is not None

    @property
    def complete(self) -> bool:
        """Check whether a started graph has finished with no remaining node."""
        return self.state is not None and self.next_node is None


@dataclass(frozen=True, slots=True)
class NodeExecution:
    """Result of one node for the UI, exports and tests."""

    thread_id: str
    role: AgentRole
    round_number: int
    state: AgentState
    content: Any
    input_prompt: dict[str, str]
    elapsed: float
    metrics: dict[str, Any]
    raw_output: str = ""

    def to_message(self) -> dict[str, Any]:
        """Build a history entry shared by UI views and exported artifacts."""
        message = {
            "role": self.role,
            "round": self.round_number,
            "content": self.content,
            "elapsed": self.elapsed,
            "metrics": self.metrics,
            "input_prompt": self.input_prompt,
        }
        # Keep raw output for structured responses only. Free text duplicates the final message.
        if self.role in STRUCTURED_NODES:
            message["raw_output"] = self.raw_output
        return message


@dataclass(frozen=True, slots=True)
class PreparedNode:
    """Next node and input prompt available for display before the model call."""

    thread_id: str
    role: AgentRole
    round_number: int
    state_before: AgentState
    input_prompt: dict[str, str]
    graph_input: AgentState | None = None


class DiscussionExecutionError(RuntimeError):
    """Report a node failure with the role that failed."""

    def __init__(self, role: str, cause: Exception):
        """Keep the failing role and original exception."""
        super().__init__(f"{role} failed: {cause}")
        self.role = role
        self.__cause__ = cause

    @property
    def public_message(self) -> str:
        """Return a message safe for display without internal exception details."""
        return f"The {self.role} step failed. Check the server logs for details."


class DiscussionInputError(ValueError):
    """Public input error the user can correct at a Human Checkpoint."""
