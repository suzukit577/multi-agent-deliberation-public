"""Define structured options, issue responses and feedback responses for the Strategist."""

from pydantic import BaseModel, ConfigDict, Field


class OptionOutput(BaseModel):
    """One option under consideration."""

    model_config = ConfigDict(json_schema_extra={"description": "比較対象となる単一の選択肢"})

    option_id: str = ""
    name: str
    summary: str
    advantages: list[str] = Field(default_factory=list)
    drawbacks: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)


class IssueResponseOutput(BaseModel):
    """Change to the proposal in response to an existing issue."""

    model_config = ConfigDict(json_schema_extra={"description": "既存論点に対して提案へ反映した変更"})

    issue_id: str
    response: str
    change: str
    affected_option_ids: list[str] = Field(default_factory=list)


class FeedbackResponseOutput(BaseModel):
    """Response to a Feedback Item and resulting change to the proposal."""

    model_config = ConfigDict(json_schema_extra={"description": "単一Feedback Itemへの回答と提案上の変更"})

    feedback_id: str
    response: str
    change: str = ""
    affected_option_ids: list[str] = Field(default_factory=list)


class StrategyOutput(BaseModel):
    """Strategist output with options, a provisional recommendation and traceable responses."""

    model_config = ConfigDict(
        json_schema_extra={"description": "複数案、暫定推奨、参照可能な回答をまとめたStrategist出力"}
    )

    options: list[OptionOutput] = Field(default_factory=list)
    recommended_option_name: str = ""
    comparison_summary: str = ""
    issue_responses: list[IssueResponseOutput] = Field(default_factory=list)
    feedback_responses: list[FeedbackResponseOutput] = Field(default_factory=list)
    revision_summary: list[str] = Field(default_factory=list)
