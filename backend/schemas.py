"""FastAPIが受理するrequest schema"""

from typing import Annotated, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, field_validator

from deliberation.roles import PERSPECTIVE_IDS
from settings import settings

InterventionType = Literal["brief_submission", "decision_submission", "stop_request"]
InputItem = Annotated[str, Field(max_length=settings.max_input_item_chars)]
BriefItem = Annotated[str, Field(max_length=settings.max_brief_item_chars)]
IssueId = Annotated[str, Field(max_length=32)]

# Providerへ渡る設定値もAPI境界で抑え、極端に大きなpayloadをworkerまで運ばない
ModelId = Annotated[str, Field(max_length=120)]
RunProfileName = Literal["focused", "standard", "thorough"]
ReasoningEffortName = Literal["none", "low", "medium"]


def _default_run_profile() -> RunProfileName:
    """環境設定を公開APIで受理できるrun profileへ制限する"""
    if settings.default_run_profile in {"focused", "standard", "thorough"}:
        return cast(RunProfileName, settings.default_run_profile)
    return "standard"


def _default_reasoning_effort() -> ReasoningEffortName:
    """環境設定を公開APIで受理できる推論強度へ制限する"""
    if settings.openai_reasoning_effort in {"none", "low", "medium"}:
        return cast(ReasoningEffortName, settings.openai_reasoning_effort)
    return "low"


class StrictRequest(BaseModel):
    """公開requestに未定義fieldを混入させない共通schema"""

    model_config = ConfigDict(extra="forbid")


class DiscussionCreate(StrictRequest):
    """新しい熟議で固定するintakeとOpenAI実行設定"""

    question: str = Field(min_length=1, max_length=settings.max_question_length)
    context: str = Field(default="", max_length=settings.max_context_length)
    constraints: list[InputItem] = Field(default_factory=list, max_length=settings.max_input_items)
    stakeholders: list[InputItem] = Field(default_factory=list, max_length=settings.max_input_items)
    run_profile: RunProfileName = _default_run_profile()
    model: ModelId = ""
    reasoning_effort: ReasoningEffortName = _default_reasoning_effort()
    web_search_enabled: bool = True

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        """空白だけの意思決定質問を拒否し、正規化済み文字列を返す"""
        # downstreamの成果物やproviderで終端扱いされ得るNULをAPI境界でも除去する
        normalized = value.strip().replace("\x00", "")
        if not normalized:
            raise ValueError("Enter a decision question.")
        return normalized


class BriefSubmission(StrictRequest):
    """ユーザーが確認・編集したDecision Brief"""

    decision_statement: str = Field(default="", max_length=settings.max_brief_chars)
    scope: str = Field(default="", max_length=settings.max_brief_chars)
    desired_output: str = Field(default="", max_length=settings.max_brief_chars)
    success_state: str = Field(default="", max_length=settings.max_brief_chars)
    decision_criteria: list[BriefItem] = Field(default_factory=list, max_length=settings.max_brief_items)
    constraints: list[BriefItem] = Field(default_factory=list, max_length=settings.max_brief_items)
    research_questions: list[BriefItem] = Field(default_factory=list, max_length=settings.max_brief_items)
    selected_perspectives: list[str] = Field(default_factory=list, max_length=3)

    @field_validator("selected_perspectives")
    @classmethod
    def validate_perspectives(cls, values: list[str]) -> list[str]:
        """登録外の専門視点IDをAPI境界で拒否する"""
        if any(value not in PERSPECTIVE_IDS for value in values):
            raise ValueError("Select only the review perspectives listed.")
        return values


class DecisionSubmission(StrictRequest):
    """最終Human Checkpointの承認または追加検討指示"""

    action: Literal["accept", "continue"] = "accept"
    feedback: str = Field(default="", max_length=settings.max_feedback_length)
    target_issue_ids: list[IssueId] = Field(default_factory=list, max_length=settings.max_tracked_issues)


class BriefInterventionCreate(StrictRequest):
    """Decision Briefの確認・編集結果を提出する介入"""

    type: Literal["brief_submission"]
    brief: BriefSubmission


class DecisionInterventionCreate(StrictRequest):
    """最終推奨の承認または追加検討を提出する介入"""

    type: Literal["decision_submission"]
    action: Literal["accept", "continue"] = "accept"
    feedback: str = Field(default="", max_length=settings.max_feedback_length)
    target_issue_ids: list[IssueId] = Field(default_factory=list, max_length=settings.max_tracked_issues)


class StopInterventionCreate(StrictRequest):
    """実行中または入力待ちの議論に停止を要求する介入"""

    type: Literal["stop_request"]


InterventionCreate = Annotated[
    BriefInterventionCreate | DecisionInterventionCreate | StopInterventionCreate,
    Field(discriminator="type"),
]
