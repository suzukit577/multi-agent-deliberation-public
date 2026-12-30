import type {
  AgentMessage,
  AgentRole,
  DiscussionView,
  MetricsSummary,
} from "./domain/runtime";

// Share terminal states between SSE teardown and controls across screens.
export const terminalStatuses = new Set(["stopped", "complete", "failed"]);

export const roleLabels: Record<AgentRole | string, string> = {
  facilitator: "Facilitator",
  facilitator_brief: "Facilitator",
  researcher: "Researcher",
  strategist: "Options analyst",
  strategist_response: "Options analyst (reply)",
  review_panel: "Expert reviews",
  challenger: "Critic",
  facilitator_synthesis: "Facilitator",
  decision_editor: "Recorder",
};

export function messagesByRound(
  messages: AgentMessage[],
): Map<number, AgentMessage[]> {
  const rounds = new Map<number, AgentMessage[]>();
  // Keep the brief and final record in their dedicated views to avoid repeating them in cycle history.
  for (const message of messages.filter(
    (item) => item.round > 0 && item.role !== "decision_editor",
  )) {
    const current = rounds.get(message.round) ?? [];
    current.push(message);
    rounds.set(message.round, current);
  }
  return rounds;
}

export function progressFor(view: DiscussionView): number {
  if (view.status === "complete") return 100;
  if (!view.state) return 3;
  if (view.status === "waiting_brief") return 14;
  const order: AgentRole[] = [
    "facilitator_brief",
    "researcher",
    "strategist",
    "review_panel",
    "challenger",
    "strategist_response",
    "facilitator_synthesis",
    "decision_editor",
  ];
  if (view.status === "waiting_decision") return 88;
  const index = view.active_role ? order.indexOf(view.active_role) : -1;
  return index >= 0 ? Math.min(96, 10 + ((index + 1) / order.length) * 82) : 8;
}

export function formatDuration(milliseconds: number | undefined): string {
  if (!milliseconds) return "0.0 s";
  return `${(milliseconds / 1000).toFixed(1)} s`;
}

export function metricFacts(
  metrics: MetricsSummary,
): Array<{ label: string; value: string }> {
  return [
    { label: "Model calls", value: String(metrics.calls ?? 0) },
    {
      label: "Input tokens",
      value: (metrics.prompt_tokens ?? 0).toLocaleString(),
    },
    {
      label: "Output tokens",
      value: (metrics.eval_tokens ?? 0).toLocaleString(),
    },
    { label: "Model time", value: formatDuration(metrics.llm_ms) },
  ];
}
