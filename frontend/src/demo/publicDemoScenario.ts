import type { AgentState } from "../domain/deliberation";
import type { DecisionCheckpoint, DiscussionView } from "../domain/runtime";
import {
  publicDemoFeedbackItems,
  publicDemoMessages,
  publicDemoTurns,
} from "./publicDemoConversation";
import {
  publicDemoBaseState,
  publicDemoBrief,
  publicDemoFinalReport,
  publicDemoIssues,
  publicDemoOptions,
  publicDemoSynthesis,
} from "./publicDemoDecisionData";

export type PublicDemoStage = "brief" | "deliberation" | "decision" | "record";

export const publicDemoStageLabels: Array<{
  id: PublicDemoStage;
  label: string;
}> = [
  { id: "brief", label: "Brief" },
  { id: "deliberation", label: "Discussion" },
  { id: "decision", label: "Decision" },
  { id: "record", label: "Final record" },
];

const checkpoint: DecisionCheckpoint = {
  kind: "decision",
  synthesis: publicDemoSynthesis,
  options: publicDemoOptions,
  can_continue: true,
  remaining_continuations: 2,
  issues: publicDemoIssues.filter((item) => item.status === "open"),
};

/** Project only the state needed for the requested stage of the static demo. */
export function publicDemoDiscussion(stage: PublicDemoStage): DiscussionView {
  const state: AgentState = {
    ...publicDemoBaseState,
    deliberation_turns:
      stage === "brief"
        ? []
        : stage === "deliberation"
          ? publicDemoTurns.slice(0, 5)
          : publicDemoTurns,
    feedback_items: stage === "brief" ? [] : publicDemoFeedbackItems,
    final_report: stage === "record" ? publicDemoFinalReport : undefined,
  };
  const messages =
    stage === "brief"
      ? publicDemoMessages.slice(0, 1)
      : stage === "deliberation"
        ? publicDemoMessages.slice(0, 5)
        : publicDemoMessages;

  return {
    id: "public-demo",
    status:
      stage === "brief"
        ? "waiting_brief"
        : stage === "deliberation"
          ? "running"
          : stage === "decision"
            ? "waiting_decision"
            : "complete",
    state,
    messages,
    interventions: [],
    next_node: null,
    interrupt_value:
      stage === "brief"
        ? { kind: "brief", brief: publicDemoBrief }
        : stage === "decision"
          ? checkpoint
          : null,
    active_role: stage === "deliberation" ? "challenger" : null,
    active_round: stage === "deliberation" ? 1 : 0,
    active_prompt:
      stage === "deliberation"
        ? {
            system:
              "Challenge the assumptions and identify conditions under which the proposal would fail.",
            user: "Assess the pilot proposal and the expert reviews.",
          }
        : {},
    active_output:
      stage === "deliberation"
        ? "I am checking how people without reliable internet access can still use the service and when to stop if peak-season work exceeds the cap."
        : "",
    event_cursor:
      publicDemoStageLabels.findIndex((item) => item.id === stage) + 1,
    error: "",
    metrics_summary: {
      calls: 9,
      prompt_tokens: 12480,
      cached_tokens: 3810,
      eval_tokens: 2940,
      llm_ms: 42800,
      tokens_per_second: 68.7,
      structured_failures: 0,
      incomplete_outputs: 0,
      slowest_role: "facilitator_synthesis",
    },
  };
}
