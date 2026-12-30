import type {
  AgentMetric,
  AgentState,
  DecisionOption,
  DeliberationIssue,
  Synthesis,
} from "./deliberation";

// Match the REST and SSE types used by the client to backend responses.
export type SessionStatus =
  | "starting"
  | "running"
  | "waiting_brief"
  | "waiting_decision"
  | "stopping"
  | "stopped"
  | "complete"
  | "failed";

export type AgentRole =
  | "facilitator_brief"
  | "researcher"
  | "strategist"
  | "strategist_response"
  | "review_panel"
  | "challenger"
  | "facilitator_synthesis"
  | "decision_editor";

export interface AgentMessage {
  role: AgentRole;
  round: number;
  content: string | Record<string, unknown> | Array<Record<string, unknown>>;
  elapsed: number;
  metrics: AgentMetric;
  input_prompt: Record<string, string>;
  raw_output?: string;
}

export interface Intervention {
  id: string;
  type: "brief_submission" | "decision_submission" | "stop_request";
  created_at: string;
  data: Record<string, unknown>;
}

export interface MetricsRole {
  role: string;
  calls: number;
  prompt_tokens: number;
  cached_tokens: number;
  eval_tokens: number;
  llm_ms: number;
  tokens_per_second: number;
  structured_failures: number;
  incomplete_outputs: number;
}

export interface MetricsSummary {
  calls?: number;
  prompt_tokens?: number;
  cached_tokens?: number;
  eval_tokens?: number;
  llm_ms?: number;
  tokens_per_second?: number;
  structured_failures?: number;
  incomplete_outputs?: number;
  slowest_role?: string;
  by_role?: MetricsRole[];
}

export interface DecisionCheckpoint {
  kind: "decision";
  synthesis: Synthesis;
  options: DecisionOption[];
  can_continue: boolean;
  remaining_continuations: number;
  issues: DeliberationIssue[];
}

export interface DiscussionView {
  id: string;
  status: SessionStatus;
  state: AgentState | null;
  messages: AgentMessage[];
  interventions: Intervention[];
  next_node: string | null;
  interrupt_value: unknown;
  active_role: AgentRole | null;
  active_round: number;
  active_prompt: Record<string, string>;
  active_output: string;
  event_cursor: number;
  error: string;
  metrics_summary: MetricsSummary;
}

export interface RuntimeConfig {
  defaults: { profile: string; reasoning_effort: string; model: string };
  profiles: Record<
    string,
    {
      label: string;
      description: string;
      reviewer_count: number;
      min_deliberation_cycles: number;
      max_deliberation_cycles: number;
      max_research_passes: number;
      max_human_continuations: number;
    }
  >;
  openai_models: Record<string, { label: string; description: string }>;
  reasoning_options: Record<string, string>;
  perspectives: Record<string, { label: string; mandate: string }>;
  examples: Record<string, { label: string; theme: string }>;
  limits: { question: number; context: number; feedback: number };
}

export interface CreateDiscussion {
  question: string;
  context: string;
  constraints: string[];
  stakeholders: string[];
  run_profile: string;
  model: string;
  reasoning_effort: string;
  web_search_enabled: boolean;
}

export interface AgentStartedEvent {
  role: AgentRole;
  round: number;
  input_prompt: Record<string, string>;
  structured: boolean;
}
