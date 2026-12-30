// Share deliberation types between structured output and display components.
export interface DecisionBrief {
  decision_statement: string;
  scope: string;
  desired_output: string;
  success_state: string;
  decision_criteria: string[];
  constraints: string[];
  research_questions: string[];
  selected_perspectives: string[];
}

export interface Evidence {
  id: string;
  title: string;
  url: string;
  claim: string;
  research_pass: number;
  research_question_ids?: string[];
  source_domain?: string;
  retrieved_at?: string;
}

export interface ResearchRequest {
  id: string;
  question: string;
  reason: string;
  priority: "high" | "medium" | "low";
  status: "pending" | "answered" | "unresolved";
  issue_ids: string[];
  feedback_ids: string[];
  evidence_ids: string[];
  created_cycle: number;
  last_research_pass: number;
}

export interface HumanDirective {
  id: string;
  action: "continue" | "accept";
  instruction: string;
  target_issue_ids: string[];
  created_cycle: number;
}

export interface DecisionOption {
  id: string;
  name: string;
  summary: string;
  advantages: string[];
  drawbacks: string[];
  conditions: string[];
  evidence_ids: string[];
}

export type IssueStatus = "open" | "resolved" | "accepted_risk";

export interface DeliberationIssue {
  id: string;
  criterion: string;
  issue: string;
  decision_impact: string;
  priority: "high" | "medium" | "low";
  status: IssueStatus;
  raised_by: string;
  affected_option_ids: string[];
  resolution: string;
  evidence_ids: string[];
  created_cycle: number;
  updated_cycle: number;
}

export interface CriterionCoverage {
  criterion: string;
  status: "tracked" | "clear" | "uncertain";
  assessment: string;
  issue_ids: string[];
}

export interface IssueAudit {
  status: "ready" | "needs_review";
  criterion_coverage: CriterionCoverage[];
  overlap_warnings: string[];
  clarity_warnings: string[];
}

export interface IssueResponse {
  issue_id: string;
  response: string;
  change: string;
  affected_option_ids: string[];
}

export interface FeedbackResponse {
  feedback_id: string;
  response: string;
  change: string;
  affected_option_ids: string[];
}

export interface FeedbackResponseAudit {
  status: "complete" | "incomplete";
  required_ids: string[];
  answered_ids: string[];
  unanswered_ids: string[];
}

export interface Strategy {
  status: "ok" | "fallback";
  recommended_option_id: string;
  comparison_summary: string;
  issue_responses: IssueResponse[];
  feedback_responses: FeedbackResponse[];
  feedback_response_audit: FeedbackResponseAudit;
  revision_summary: string[];
}

export interface FeedbackItem {
  id: string;
  cycle: number;
  source: "review_panel" | "challenger";
  source_label: string;
  source_turn_id: string;
  category: string;
  text: string;
  severity: "high" | "medium" | "low";
  requires_revision: boolean;
  affected_option_ids: string[];
  evidence_ids: string[];
}

export interface Evaluation {
  perspective_id: string;
  perspective_label: string;
  status: "ok" | "fallback" | "incomplete";
  assessment: string;
  supported_option_ids: string[];
  concerns: string[];
  conditions: string[];
  evidence_gaps: string[];
  feedback_items: FeedbackItem[];
  evidence_ids: string[];
}

export interface IssueAssessment {
  issue_id: string;
  status: IssueStatus;
  assessment: string;
}

export interface Challenge {
  valid_points: string[];
  critical_challenges: string[];
  unverified_assumptions: string[];
  missing_evidence: string[];
  failure_scenarios: string[];
  revision_requests: string[];
  feedback_items: FeedbackItem[];
  evidence_ids: string[];
  issue_assessments: IssueAssessment[];
}

export interface Synthesis {
  recommendation_id?: string;
  recommendation?: string;
  rationale?: string;
  evidence_ids?: string[];
  agreements?: string[];
  tradeoffs?: string[];
  open_questions?: string[];
  needs_more_research?: boolean;
  research_questions?: string[];
  issue_ledger?: DeliberationIssue[];
  issue_audit?: IssueAudit;
}

export interface DeliberationTurn {
  id: string;
  cycle: number;
  speaker: string;
  speaker_label: string;
  recipients: string[];
  kind:
    | "evidence"
    | "proposal"
    | "review"
    | "challenge"
    | "response"
    | "synthesis"
    | "human";
  reply_to_ids?: string[];
  research_request_ids?: string[];
  feedback_ids: string[];
  issue_ids: string[];
  evidence_ids: string[];
  content: string;
}

export interface ActionItem {
  action: string;
  owner: string;
  timing: string;
}

export interface DecisionRecord {
  title?: string;
  recommendation?: string;
  executive_summary?: string;
  rationale?: string;
  recommended_option_id?: string;
  criteria_assessment?: Array<{ criterion: string; assessment: string }>;
  options_considered?: Array<{
    option_id: string;
    disposition: string;
    reason: string;
  }>;
  supporting_evidence_ids?: string[];
  dissenting_views?: string[];
  assumptions_and_risks?: string[];
  remaining_questions?: string[];
  open_issue_ids?: string[];
  unresolved_research_request_ids?: string[];
  warnings?: string[];
  missing_review_perspective_ids?: string[];
  action_items?: ActionItem[];
}

export interface AgentMetric {
  prompt_tokens: number;
  cached_tokens: number;
  eval_tokens: number;
  llm_call_ms: number;
  response_status: string;
  incomplete_reason: string;
  output_incomplete: boolean;
  structured_ok: boolean;
  call_count: number;
  structured_failures: number;
  incomplete_outputs: number;
}

export interface AgentState {
  question?: string;
  context?: string;
  input_constraints?: string[];
  stakeholders?: string[];
  model?: string;
  reasoning_effort?: string;
  run_profile?: string;
  web_search_enabled?: boolean;
  reviewer_count?: number;
  min_deliberation_cycles?: number;
  max_deliberation_cycles?: number;
  deliberation_cycles?: number;
  research_passes?: number;
  max_research_passes?: number;
  human_continuations?: number;
  max_human_continuations?: number;
  brief?: DecisionBrief;
  human_directives?: HumanDirective[];
  research_backlog?: ResearchRequest[];
  evidence?: Evidence[];
  research_summary?: string;
  research_warnings?: string[];
  options?: DecisionOption[];
  strategy?: Strategy;
  evaluations?: Evaluation[];
  challenge?: Challenge;
  feedback_items?: FeedbackItem[];
  deliberation_turns?: DeliberationTurn[];
  issue_ledger?: DeliberationIssue[];
  issue_audit?: IssueAudit;
  synthesis?: Synthesis;
  decision_action?: "" | "accept" | "continue";
  final_report?: DecisionRecord;
  agent_metrics?: Record<string, AgentMetric[]>;
}
