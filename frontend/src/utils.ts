import type {
  AgentMessage,
  AgentRole,
  DiscussionView,
  MetricsSummary,
} from "./domain/runtime";

// terminal判定を画面ごとに重複させず、SSE切断と操作可否で同じ状態集合を使う
export const terminalStatuses = new Set(["stopped", "complete", "failed"]);

export const roleLabels: Record<AgentRole | string, string> = {
  facilitator: "進行役",
  facilitator_brief: "進行役",
  researcher: "調査担当",
  strategist: "選択肢設計",
  strategist_response: "選択肢設計（応答）",
  review_panel: "専門レビュー",
  challenger: "反証担当",
  facilitator_synthesis: "進行役",
  decision_editor: "記録担当",
};

export function messagesByRound(
  messages: AgentMessage[],
): Map<number, AgentMessage[]> {
  const rounds = new Map<number, AgentMessage[]>();
  // 判断の前提と意思決定記録は専用表示するため、検討サイクルの履歴へ重複掲載しない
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
  if (!milliseconds) return "0.0秒";
  return `${(milliseconds / 1000).toFixed(1)}秒`;
}

export function metricFacts(
  metrics: MetricsSummary,
): Array<{ label: string; value: string }> {
  return [
    { label: "LLM呼び出し", value: String(metrics.calls ?? 0) },
    {
      label: "入力トークン",
      value: (metrics.prompt_tokens ?? 0).toLocaleString(),
    },
    {
      label: "生成トークン",
      value: (metrics.eval_tokens ?? 0).toLocaleString(),
    },
    { label: "LLM処理時間", value: formatDuration(metrics.llm_ms) },
  ];
}
