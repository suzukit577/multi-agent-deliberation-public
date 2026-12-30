"""Define REST responses for snapshots, run history and Human Checkpoints."""

from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field

from backend.schemas import InterventionType
from backend.state_views import (
    AgentMetricView,
    DecisionBriefView,
    DecisionOptionView,
    DeliberationIssueView,
    DiscussionStateView,
    SynthesisView,
)
from services.discussion_models import AgentRole


class BriefCheckpointView(BaseModel):
    """Interrupt requesting edits to the Decision Brief."""

    kind: Literal["brief"]
    brief: DecisionBriefView


class DecisionCheckpointView(BaseModel):
    """Interrupt requesting approval or further deliberation."""

    kind: Literal["decision"]
    synthesis: SynthesisView
    options: list[DecisionOptionView] = Field(default_factory=list)
    can_continue: bool = False
    remaining_continuations: int = 0
    issues: list[DeliberationIssueView] = Field(default_factory=list)


CheckpointView = Annotated[BriefCheckpointView | DecisionCheckpointView, Field(discriminator="kind")]


class AgentMessageView(BaseModel):
    """Completed agent output and audit information."""

    role: AgentRole
    round: int = 0
    content: Any = None
    elapsed: float = 0.0
    metrics: AgentMetricView = Field(default_factory=AgentMetricView)
    input_prompt: dict[str, str] = Field(default_factory=dict)
    raw_output: str | None = None


class InterventionView(BaseModel):
    """Accepted intervention for the audit history and trace."""

    id: str
    type: InterventionType
    created_at: datetime
    data: dict[str, Any] = Field(default_factory=dict)


class MetricsRoleView(BaseModel):
    """Aggregated execution metrics for one role."""

    role: str
    calls: int = 0
    prompt_tokens: int = 0
    cached_tokens: int = 0
    eval_tokens: int = 0
    llm_ms: float = 0.0
    tokens_per_second: float = 0.0
    structured_failures: int = 0
    incomplete_outputs: int = 0


class MetricsSummaryView(BaseModel):
    """Metrics for the full run and each role."""

    calls: int = 0
    prompt_tokens: int = 0
    cached_tokens: int = 0
    eval_tokens: int = 0
    llm_ms: float = 0.0
    tokens_per_second: float = 0.0
    structured_failures: int = 0
    incomplete_outputs: int = 0
    slowest_role: str = ""
    by_role: list[MetricsRoleView] = Field(default_factory=list)


class DiscussionView(BaseModel):
    """Discussion snapshot for restoring the React view after reconnection."""

    id: str
    status: Literal[
        "starting",
        "running",
        "waiting_brief",
        "waiting_decision",
        "stopping",
        "stopped",
        "complete",
        "failed",
    ]
    state: DiscussionStateView | None = None
    messages: list[AgentMessageView] = Field(default_factory=list)
    interventions: list[InterventionView] = Field(default_factory=list)
    next_node: str | None = None
    interrupt_value: CheckpointView | None = None
    active_role: AgentRole | None = None
    active_round: int = 0
    active_prompt: dict[str, str] = Field(default_factory=dict)
    active_output: str = ""
    event_cursor: int = 0
    error: str = ""
    metrics_summary: MetricsSummaryView = Field(default_factory=MetricsSummaryView)


class RuntimeDefaultsView(BaseModel):
    """Default settings returned to the start screen."""

    profile: str
    reasoning_effort: Literal["none", "low", "medium"]
    model: str


class RunProfileView(BaseModel):
    """Display information and budget for a run profile."""

    label: str
    description: str
    reviewer_count: int
    min_deliberation_cycles: int
    max_deliberation_cycles: int
    max_research_passes: int
    max_human_continuations: int


class ModelPresetView(BaseModel):
    """OpenAI model option for the start screen."""

    label: str
    description: str


class PerspectiveView(BaseModel):
    """Specialist perspective available to the Facilitator."""

    label: str
    mandate: str


class ExampleView(BaseModel):
    """Fictional example for the start screen."""

    label: str
    theme: str


class RuntimeLimitsView(BaseModel):
    """Character limits for client-side validation."""

    question: int
    context: int
    feedback: int


class RuntimeConfigView(BaseModel):
    """Public settings required by the start screen."""

    defaults: RuntimeDefaultsView
    profiles: dict[str, RunProfileView]
    openai_models: dict[str, ModelPresetView]
    reasoning_options: dict[str, str]
    perspectives: dict[str, PerspectiveView]
    examples: dict[str, ExampleView]
    limits: RuntimeLimitsView
