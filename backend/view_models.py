"""REST snapshot、実行履歴、Human Checkpointのresponse契約"""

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
    """Decision Briefの編集を要求するinterrupt値"""

    kind: Literal["brief"]
    brief: DecisionBriefView


class DecisionCheckpointView(BaseModel):
    """推奨案の承認または追加検討を要求するinterrupt値"""

    kind: Literal["decision"]
    synthesis: SynthesisView
    options: list[DecisionOptionView] = Field(default_factory=list)
    can_continue: bool = False
    remaining_continuations: int = 0
    issues: list[DeliberationIssueView] = Field(default_factory=list)


CheckpointView = Annotated[BriefCheckpointView | DecisionCheckpointView, Field(discriminator="kind")]


class AgentMessageView(BaseModel):
    """確定済みAgent出力と監査情報"""

    role: AgentRole
    round: int = 0
    content: Any = None
    elapsed: float = 0.0
    metrics: AgentMetricView = Field(default_factory=AgentMetricView)
    input_prompt: dict[str, str] = Field(default_factory=dict)
    raw_output: str | None = None


class InterventionView(BaseModel):
    """監査履歴とtraceに保存する受理済み介入"""

    id: str
    type: InterventionType
    created_at: datetime
    data: dict[str, Any] = Field(default_factory=dict)


class MetricsRoleView(BaseModel):
    """単一Agent roleの集約済み実行メトリクス"""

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
    """実行全体とrole別のメトリクス集計"""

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
    """Reactが再接続時にも画面を復元できる議論snapshot"""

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
    """開始画面へ返す既定実行設定"""

    profile: str
    reasoning_effort: Literal["none", "low", "medium"]
    model: str


class RunProfileView(BaseModel):
    """実行モードごとの表示情報とbudget"""

    label: str
    description: str
    reviewer_count: int
    min_deliberation_cycles: int
    max_deliberation_cycles: int
    max_research_passes: int
    max_human_continuations: int


class ModelPresetView(BaseModel):
    """開始画面へ公開するOpenAIモデル候補"""

    label: str
    description: str


class PerspectiveView(BaseModel):
    """Facilitatorが選択できる専門視点"""

    label: str
    mandate: str


class ExampleView(BaseModel):
    """開始画面へ表示する架空の例題"""

    label: str
    theme: str


class RuntimeLimitsView(BaseModel):
    """Frontend入力検証へ公開する文字数上限"""

    question: int
    context: int
    feedback: int


class RuntimeConfigView(BaseModel):
    """開始画面に必要な公開設定のresponse契約"""

    defaults: RuntimeDefaultsView
    profiles: dict[str, RunProfileView]
    openai_models: dict[str, ModelPresetView]
    reasoning_options: dict[str, str]
    perspectives: dict[str, PerspectiveView]
    examples: dict[str, ExampleView]
    limits: RuntimeLimitsView
