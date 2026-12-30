"""Define the Facilitator's structured output schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DecisionBriefOutput(BaseModel):
    """Decision Brief for the first Human Checkpoint."""

    model_config = ConfigDict(json_schema_extra={"description": "最初のHuman Checkpointへ提示するDecision Brief"})

    decision_statement: str
    scope: str
    desired_output: str
    success_state: str
    decision_criteria: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    research_questions: list[str] = Field(default_factory=list)
    selected_perspectives: list[str] = Field(default_factory=list)


class IssueUpdateOutput(BaseModel):
    """One issue added or updated by the Facilitator."""

    model_config = ConfigDict(json_schema_extra={"description": "Facilitatorが追加または更新する単一論点"})

    id: str = ""
    criterion: str
    issue: str
    decision_impact: str
    priority: Literal["high", "medium", "low"] = "medium"
    status: Literal["open", "resolved", "accepted_risk"] = "open"
    raised_by: str = "Facilitator"
    affected_option_ids: list[str] = Field(default_factory=list)
    resolution: str = ""
    evidence_ids: list[str] = Field(default_factory=list)


class CriterionCoverageOutput(BaseModel):
    """Coverage of one decision criterion by the issues."""

    model_config = ConfigDict(json_schema_extra={"description": "1つの判断基準に対する論点の網羅状況"})

    criterion: str
    status: Literal["tracked", "clear", "uncertain"] = "uncertain"
    assessment: str
    issue_ids: list[str] = Field(default_factory=list)


class IssueAuditOutput(BaseModel):
    """The Facilitator's assessment of issue coverage, duplication and clarity."""

    model_config = ConfigDict(
        json_schema_extra={"description": "論点集合の網羅性、重複、明瞭性に関するFacilitatorの監査結果"}
    )

    criterion_coverage: list[CriterionCoverageOutput] = Field(default_factory=list)
    overlap_warnings: list[str] = Field(default_factory=list)
    clarity_warnings: list[str] = Field(default_factory=list)


class ResearchRequestOutput(BaseModel):
    """Question requiring more research with its supporting feedback and issues."""

    model_config = ConfigDict(json_schema_extra={"description": "追加調査が必要な質問と、その根拠となるFeedback・論点"})

    question: str
    reason: str
    priority: Literal["high", "medium", "low"] = "medium"
    issue_ids: list[str] = Field(default_factory=list)
    feedback_ids: list[str] = Field(default_factory=list)


class SynthesisOutput(BaseModel):
    """Recommendation and issue updates for final review."""

    model_config = ConfigDict(json_schema_extra={"description": "最終確認前に統合する推奨案と論点更新"})

    recommendation_id: str = ""
    recommendation: str = ""
    rationale: str = ""
    evidence_ids: list[str] = Field(default_factory=list)
    agreements: list[str] = Field(default_factory=list)
    tradeoffs: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    needs_more_research: bool = False
    research_questions: list[str] = Field(default_factory=list)
    research_requests: list[ResearchRequestOutput] = Field(default_factory=list)
    issue_updates: list[IssueUpdateOutput] = Field(default_factory=list)
    issue_audit: IssueAuditOutput = Field(default_factory=IssueAuditOutput)
