"""Strategistの選択肢、論点回答、Feedback回答の構造化出力を定義する"""

from pydantic import BaseModel, Field


class OptionOutput(BaseModel):
    """比較対象となる単一の選択肢"""

    option_id: str = ""
    name: str
    summary: str
    advantages: list[str] = Field(default_factory=list)
    drawbacks: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)


class IssueResponseOutput(BaseModel):
    """既存論点に対して提案へ反映した変更"""

    issue_id: str
    response: str
    change: str
    affected_option_ids: list[str] = Field(default_factory=list)


class FeedbackResponseOutput(BaseModel):
    """単一Feedback Itemへの回答と提案上の変更"""

    feedback_id: str
    response: str
    change: str = ""
    affected_option_ids: list[str] = Field(default_factory=list)


class StrategyOutput(BaseModel):
    """複数案、暫定推奨、参照可能な回答をまとめたStrategist出力"""

    options: list[OptionOutput] = Field(default_factory=list)
    recommended_option_name: str = ""
    comparison_summary: str = ""
    issue_responses: list[IssueResponseOutput] = Field(default_factory=list)
    feedback_responses: list[FeedbackResponseOutput] = Field(default_factory=list)
    revision_summary: list[str] = Field(default_factory=list)
