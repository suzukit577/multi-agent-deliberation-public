"""LangGraph stateをREST snapshotへ公開する型付きread model"""

from typing import Literal

from pydantic import BaseModel, Field


class DecisionBriefView(BaseModel):
    """人間が確認する意思決定の前提と調査範囲"""

    decision_statement: str = ""
    scope: str = ""
    desired_output: str = ""
    success_state: str = ""
    decision_criteria: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    research_questions: list[str] = Field(default_factory=list)
    selected_perspectives: list[str] = Field(default_factory=list)


class EvidenceView(BaseModel):
    """画面と成果物から参照する公開情報の根拠"""

    id: str = ""
    title: str = ""
    url: str = ""
    claim: str = ""
    research_pass: int = 0
    research_question_ids: list[str] = Field(default_factory=list)
    source_domain: str = ""
    retrieved_at: str = ""


class ResearchRequestView(BaseModel):
    """調査要求とEvidenceの対応状態"""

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
    """Human Checkpointで受理した追加指示"""

    id: str = ""
    action: Literal["continue", "accept"] = "continue"
    instruction: str = ""
    target_issue_ids: list[str] = Field(default_factory=list)
    created_cycle: int = 0


class DecisionOptionView(BaseModel):
    """比較対象となる単一の意思決定案"""

    id: str = ""
    name: str = ""
    summary: str = ""
    advantages: list[str] = Field(default_factory=list)
    drawbacks: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)


class DeliberationIssueView(BaseModel):
    """判断基準へひも付く追跡対象の論点"""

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
    """判断基準ごとの論点網羅状況"""

    criterion: str = ""
    status: Literal["tracked", "clear", "uncertain"] = "uncertain"
    assessment: str = ""
    issue_ids: list[str] = Field(default_factory=list)


class IssueAuditView(BaseModel):
    """論点集合の抜け、重複、曖昧さに関する監査結果"""

    status: Literal["ready", "needs_review"] = "needs_review"
    criterion_coverage: list[CriterionCoverageView] = Field(default_factory=list)
    overlap_warnings: list[str] = Field(default_factory=list)
    clarity_warnings: list[str] = Field(default_factory=list)


class FeedbackItemView(BaseModel):
    """専門レビューまたは反証から登録された指摘"""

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
    """Strategistが既存論点へ行った回答と変更"""

    issue_id: str = ""
    response: str = ""
    change: str = ""
    affected_option_ids: list[str] = Field(default_factory=list)


class FeedbackResponseView(BaseModel):
    """Strategistが単一Feedbackへ行った回答と変更"""

    feedback_id: str = ""
    response: str = ""
    change: str = ""
    affected_option_ids: list[str] = Field(default_factory=list)


class FeedbackResponseAuditView(BaseModel):
    """修正必須Feedbackへの回答充足状況"""

    status: Literal["complete", "incomplete"] = "complete"
    required_ids: list[str] = Field(default_factory=list)
    answered_ids: list[str] = Field(default_factory=list)
    unanswered_ids: list[str] = Field(default_factory=list)


class StrategyView(BaseModel):
    """Strategistの暫定推奨と指摘への回答"""

    status: Literal["ok", "fallback"] = "ok"
    recommended_option_id: str = ""
    comparison_summary: str = ""
    issue_responses: list[IssueResponseView] = Field(default_factory=list)
    feedback_responses: list[FeedbackResponseView] = Field(default_factory=list)
    feedback_response_audit: FeedbackResponseAuditView = Field(default_factory=FeedbackResponseAuditView)
    revision_summary: list[str] = Field(default_factory=list)


class EvaluationView(BaseModel):
    """単一専門視点の取得状態と選択肢評価"""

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
    """Challengerによる既存論点の状態評価"""

    issue_id: str = ""
    status: Literal["open", "resolved", "accepted_risk"] = "open"
    assessment: str = ""


class ChallengeView(BaseModel):
    """Challengerの支持点、反論、Evidence不足、論点評価"""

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
    """単一LLM呼び出しの公開可能な計測値"""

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
    """返信先と参照IDを持つAgentまたは人間の発言"""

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
    """最終確認前に統合された推奨と未解決事項"""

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
    """担当と時期を持つDecision Recordの実行項目"""

    action: str = ""
    owner: str = ""
    timing: str = ""


class CriterionAssessmentView(BaseModel):
    """最終推奨の判断基準別評価"""

    criterion: str = ""
    assessment: str = ""


class OptionDispositionView(BaseModel):
    """比較した選択肢の採否と理由"""

    option_id: str = ""
    disposition: str = ""
    reason: str = ""


class DecisionRecordView(BaseModel):
    """人間の承認後に公開する最終意思決定記録"""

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
    """Frontendと成果物へ公開するLangGraph stateの安定した投影"""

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
