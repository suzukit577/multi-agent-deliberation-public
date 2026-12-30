"""Expose LangGraph state through typed views in REST snapshots."""

from typing import Literal

from pydantic import BaseModel, Field


class DecisionBriefView(BaseModel):
    """Decision assumptions and research scope for human review."""

    decision_statement: str = ""
    scope: str = ""
    desired_output: str = ""
    success_state: str = ""
    decision_criteria: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    research_questions: list[str] = Field(default_factory=list)
    selected_perspectives: list[str] = Field(default_factory=list)


class EvidenceView(BaseModel):
    """Evidence from public sources cited in the UI and exported artifacts."""

    id: str = ""
    title: str = ""
    url: str = ""
    claim: str = ""
    research_pass: int = 0
    research_question_ids: list[str] = Field(default_factory=list)
    source_domain: str = ""
    retrieved_at: str = ""


class ResearchRequestView(BaseModel):
    """Mapping between a research request and its supporting evidence."""

    id: str = ""
    question: str = ""
    reason: str = ""
    priority: Literal["high", "medium", "low"] = "medium"
    status: Literal["pending", "answered", "unresolved"] = "pending"
    issue_ids: list[str] = Field(default_factory=list)
    feedback_ids: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    created_cycle: int = 0
    last_research_pass: int = 0


class HumanDirectiveView(BaseModel):
    """Additional instruction accepted at a Human Checkpoint."""

    id: str = ""
    action: Literal["continue", "accept"] = "continue"
    instruction: str = ""
    target_issue_ids: list[str] = Field(default_factory=list)
    created_cycle: int = 0


class DecisionOptionView(BaseModel):
    """One candidate decision."""

    id: str = ""
    name: str = ""
    summary: str = ""
    advantages: list[str] = Field(default_factory=list)
    drawbacks: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)


class DeliberationIssueView(BaseModel):
    """Tracked issue associated with a decision criterion."""

    id: str = ""
    criterion: str = ""
    issue: str = ""
    decision_impact: str = ""
    priority: Literal["high", "medium", "low"] = "medium"
    status: Literal["open", "resolved", "accepted_risk"] = "open"
    raised_by: str = ""
    affected_option_ids: list[str] = Field(default_factory=list)
    resolution: str = ""
    evidence_ids: list[str] = Field(default_factory=list)
    created_cycle: int = 0
    updated_cycle: int = 0


class CriterionCoverageView(BaseModel):
    """Issue coverage for one criterion."""

    criterion: str = ""
    status: Literal["tracked", "clear", "uncertain"] = "uncertain"
    assessment: str = ""
    issue_ids: list[str] = Field(default_factory=list)


class IssueAuditView(BaseModel):
    """Audit of gaps, overlap and ambiguity across issues."""

    status: Literal["ready", "needs_review"] = "needs_review"
    criterion_coverage: list[CriterionCoverageView] = Field(default_factory=list)
    overlap_warnings: list[str] = Field(default_factory=list)
    clarity_warnings: list[str] = Field(default_factory=list)


class FeedbackItemView(BaseModel):
    """Finding recorded during specialist review or challenge."""

    id: str = ""
    cycle: int = 0
    source: Literal["review_panel", "challenger"] = "challenger"
    source_label: str = ""
    source_turn_id: str = ""
    category: str = ""
    text: str = ""
    severity: Literal["high", "medium", "low"] = "medium"
    requires_revision: bool = False
    affected_option_ids: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)


class IssueResponseView(BaseModel):
    """The Strategist's response and changes to an existing issue."""

    issue_id: str = ""
    response: str = ""
    change: str = ""
    affected_option_ids: list[str] = Field(default_factory=list)


class FeedbackResponseView(BaseModel):
    """The Strategist's response and changes for one feedback item."""

    feedback_id: str = ""
    response: str = ""
    change: str = ""
    affected_option_ids: list[str] = Field(default_factory=list)


class FeedbackResponseAuditView(BaseModel):
    """Coverage of feedback that requires changes."""

    status: Literal["complete", "incomplete"] = "complete"
    required_ids: list[str] = Field(default_factory=list)
    answered_ids: list[str] = Field(default_factory=list)
    unanswered_ids: list[str] = Field(default_factory=list)


class StrategyView(BaseModel):
    """The Strategist's provisional recommendation and replies to feedback."""

    status: Literal["ok", "fallback"] = "ok"
    recommended_option_id: str = ""
    comparison_summary: str = ""
    issue_responses: list[IssueResponseView] = Field(default_factory=list)
    feedback_responses: list[FeedbackResponseView] = Field(default_factory=list)
    feedback_response_audit: FeedbackResponseAuditView = Field(default_factory=FeedbackResponseAuditView)
    revision_summary: list[str] = Field(default_factory=list)


class EvaluationView(BaseModel):
    """Retrieval status and assessment of options for one specialist perspective."""

    perspective_id: str = ""
    perspective_label: str = ""
    status: Literal["ok", "fallback", "incomplete"] = "fallback"
    assessment: str = ""
    supported_option_ids: list[str] = Field(default_factory=list)
    concerns: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    evidence_gaps: list[str] = Field(default_factory=list)
    feedback_items: list[FeedbackItemView] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)


class IssueAssessmentView(BaseModel):
    """The Challenger's assessment of an existing issue's status."""

    issue_id: str = ""
    status: Literal["open", "resolved", "accepted_risk"] = "open"
    assessment: str = ""


class ChallengeView(BaseModel):
    """Support, objections, gaps in evidence and issue assessments from the Challenger."""

    valid_points: list[str] = Field(default_factory=list)
    critical_challenges: list[str] = Field(default_factory=list)
    unverified_assumptions: list[str] = Field(default_factory=list)
    missing_evidence: list[str] = Field(default_factory=list)
    failure_scenarios: list[str] = Field(default_factory=list)
    revision_requests: list[str] = Field(default_factory=list)
    feedback_items: list[FeedbackItemView] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    issue_assessments: list[IssueAssessmentView] = Field(default_factory=list)


class AgentMetricView(BaseModel):
    """Metrics suitable for disclosure from one model call."""

    prompt_tokens: int = 0
    cached_tokens: int = 0
    eval_tokens: int = 0
    llm_call_ms: float = 0.0
    response_status: str = ""
    incomplete_reason: str = ""
    output_incomplete: bool = False
    structured_ok: bool = False
    call_count: int = 1
    structured_failures: int = 0
    incomplete_outputs: int = 0


class DeliberationTurnView(BaseModel):
    """Agent or human contribution with reply targets and reference IDs."""

    id: str = ""
    cycle: int = 0
    speaker: str = ""
    speaker_label: str = ""
    recipients: list[str] = Field(default_factory=list)
    kind: Literal["evidence", "proposal", "review", "challenge", "response", "synthesis", "human"] = "review"
    reply_to_ids: list[str] = Field(default_factory=list)
    research_request_ids: list[str] = Field(default_factory=list)
    feedback_ids: list[str] = Field(default_factory=list)
    issue_ids: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    content: str = ""


class SynthesisView(BaseModel):
    """Consolidated recommendation and open questions before final review."""

    recommendation_id: str = ""
    recommendation: str = ""
    rationale: str = ""
    evidence_ids: list[str] = Field(default_factory=list)
    agreements: list[str] = Field(default_factory=list)
    tradeoffs: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    needs_more_research: bool = False
    research_questions: list[str] = Field(default_factory=list)
    issue_ledger: list[DeliberationIssueView] = Field(default_factory=list)
    issue_audit: IssueAuditView | None = None


class ActionItemView(BaseModel):
    """Action in the Decision Record with an owner and timing."""

    action: str = ""
    owner: str = ""
    timing: str = ""


class CriterionAssessmentView(BaseModel):
    """Assessment of the final recommendation against one criterion."""

    criterion: str = ""
    assessment: str = ""


class OptionDispositionView(BaseModel):
    """Decision and rationale for a candidate option."""

    option_id: str = ""
    disposition: str = ""
    reason: str = ""


class DecisionRecordView(BaseModel):
    """Final Decision Record available after human approval."""

    title: str = ""
    recommendation: str = ""
    executive_summary: str = ""
    rationale: str = ""
    recommended_option_id: str = ""
    criteria_assessment: list[CriterionAssessmentView] = Field(default_factory=list)
    options_considered: list[OptionDispositionView] = Field(default_factory=list)
    supporting_evidence_ids: list[str] = Field(default_factory=list)
    dissenting_views: list[str] = Field(default_factory=list)
    assumptions_and_risks: list[str] = Field(default_factory=list)
    remaining_questions: list[str] = Field(default_factory=list)
    open_issue_ids: list[str] = Field(default_factory=list)
    unresolved_research_request_ids: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    missing_review_perspective_ids: list[str] = Field(default_factory=list)
    action_items: list[ActionItemView] = Field(default_factory=list)


class DiscussionStateView(BaseModel):
    """Stable view of LangGraph state for the UI and exported artifacts."""

    question: str = ""
    context: str = ""
    input_constraints: list[str] = Field(default_factory=list)
    stakeholders: list[str] = Field(default_factory=list)
    model: str = ""
    reasoning_effort: Literal["none", "low", "medium"] = "low"
    run_profile: str = ""
    web_search_enabled: bool = False
    reviewer_count: int = 0
    min_deliberation_cycles: int = 0
    max_deliberation_cycles: int = 0
    max_research_passes: int = 0
    max_human_continuations: int = 0
    deliberation_cycles: int = 0
    research_passes: int = 0
    human_continuations: int = 0
    brief: DecisionBriefView = Field(default_factory=DecisionBriefView)
    human_directives: list[HumanDirectiveView] = Field(default_factory=list)
    research_backlog: list[ResearchRequestView] = Field(default_factory=list)
    evidence: list[EvidenceView] = Field(default_factory=list)
    research_summary: str = ""
    research_warnings: list[str] = Field(default_factory=list)
    options: list[DecisionOptionView] = Field(default_factory=list)
    strategy: StrategyView = Field(default_factory=StrategyView)
    evaluations: list[EvaluationView] = Field(default_factory=list)
    challenge: ChallengeView = Field(default_factory=ChallengeView)
    feedback_items: list[FeedbackItemView] = Field(default_factory=list)
    deliberation_turns: list[DeliberationTurnView] = Field(default_factory=list)
    issue_ledger: list[DeliberationIssueView] = Field(default_factory=list)
    issue_audit: IssueAuditView = Field(default_factory=IssueAuditView)
    synthesis: SynthesisView = Field(default_factory=SynthesisView)
    decision_action: Literal["", "accept", "continue"] = ""
    final_report: DecisionRecordView = Field(default_factory=DecisionRecordView)
    agent_metrics: dict[str, list[AgentMetricView]] = Field(default_factory=dict)
