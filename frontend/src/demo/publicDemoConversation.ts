import type { DeliberationTurn, FeedbackItem } from "../domain/deliberation";
import type { AgentMessage } from "../domain/runtime";

export const publicDemoFeedbackItems: FeedbackItem[] = [
  {
    id: "F1",
    cycle: 1,
    source: "review_panel",
    source_label: "Operations review",
    source_turn_id: "T3",
    category: "Feasibility",
    text: "The proposal lacks a peak-season workload cap and a stopping rule.",
    severity: "high",
    requires_revision: true,
    affected_option_ids: ["O1", "O2"],
    evidence_ids: ["E2"],
  },
  {
    id: "F2",
    cycle: 1,
    source: "challenger",
    source_label: "Critic",
    source_turn_id: "T5",
    category: "Equity",
    text: "People who cannot easily go online need another way to book.",
    severity: "medium",
    requires_revision: true,
    affected_option_ids: ["O1", "O2"],
    evidence_ids: [],
  },
];

export const publicDemoTurns: DeliberationTurn[] = [
  {
    id: "T1",
    cycle: 1,
    speaker: "researcher",
    speaker_label: "Researcher",
    recipients: ["strategist", "review_panel"],
    kind: "evidence",
    reply_to_ids: [],
    research_request_ids: ["RQ1", "RQ2"],
    feedback_ids: [],
    issue_ids: [],
    evidence_ids: ["E1", "E2"],
    content:
      "Some respondents want evening sessions, but the staffing estimate covers ordinary weeks only.",
  },
  {
    id: "T2",
    cycle: 1,
    speaker: "strategist",
    speaker_label: "Options analyst",
    recipients: ["review_panel", "challenger"],
    kind: "proposal",
    reply_to_ids: ["T1"],
    feedback_ids: [],
    issue_ids: ["I1", "I2"],
    evidence_ids: ["E1", "E2"],
    content:
      "I suggest an eight-week pilot to measure demand and workload together.",
  },
  {
    id: "T3",
    cycle: 1,
    speaker: "review_panel",
    speaker_label: "Operations review",
    recipients: ["strategist"],
    kind: "review",
    reply_to_ids: ["T2"],
    feedback_ids: ["F1"],
    issue_ids: ["I2"],
    evidence_ids: ["E2"],
    content:
      "Set a workload cap that applies in peak season and specify when to cut slots if staff exceed it.",
  },
  {
    id: "T4",
    cycle: 1,
    speaker: "review_panel",
    speaker_label: "User review",
    recipients: ["strategist"],
    kind: "review",
    reply_to_ids: ["T2"],
    feedback_ids: [],
    issue_ids: ["I1"],
    evidence_ids: ["E1"],
    content:
      "Track the share of first-time visitors alongside bookings to see whom the service reaches.",
  },
  {
    id: "T5",
    cycle: 1,
    speaker: "challenger",
    speaker_label: "Critic",
    recipients: ["strategist", "facilitator_synthesis"],
    kind: "challenge",
    reply_to_ids: ["T2", "T4"],
    feedback_ids: ["F2"],
    issue_ids: ["I3"],
    evidence_ids: [],
    content:
      "An online-only service could exclude people without a device or reliable internet access.",
  },
  {
    id: "T6",
    cycle: 1,
    speaker: "strategist_response",
    speaker_label: "Options analyst",
    recipients: ["review_panel", "challenger", "facilitator_synthesis"],
    kind: "response",
    reply_to_ids: ["T3", "T5"],
    feedback_ids: ["F1", "F2"],
    issue_ids: ["I2", "I3"],
    evidence_ids: ["E2"],
    content:
      "I will add a six-hour weekly stopping threshold to O1 and keep in-person sessions and phone booking.",
  },
  {
    id: "T7",
    cycle: 1,
    speaker: "facilitator_synthesis",
    speaker_label: "Facilitator",
    recipients: ["human"],
    kind: "synthesis",
    reply_to_ids: ["T3", "T4", "T5", "T6"],
    feedback_ids: ["F1", "F2"],
    issue_ids: ["I1", "I2", "I3"],
    evidence_ids: ["E1", "E2"],
    content:
      "I recommend a limited pilot with a stopping rule. Peak-season workload remains open.",
  },
];

function message(role: AgentMessage["role"], round: number): AgentMessage {
  /** Populate the workflow history with clearly fictional prompts and outputs. */
  return {
    role,
    round,
    content: "Scripted demo output",
    elapsed: 1.2,
    metrics: {
      prompt_tokens: 0,
      cached_tokens: 0,
      eval_tokens: 0,
      llm_call_ms: 1200,
      response_status: "completed",
      incomplete_reason: "",
      output_incomplete: false,
      structured_ok: true,
      call_count: 1,
      structured_failures: 0,
      incomplete_outputs: 0,
    },
    input_prompt: {
      system: "Scripted demo instructions",
      user: "Fictional demo input",
    },
    raw_output: '{"demo": true}',
  };
}

export const publicDemoMessages = [
  message("facilitator_brief", 0),
  message("researcher", 1),
  message("strategist", 1),
  message("review_panel", 1),
  message("challenger", 1),
  message("strategist_response", 1),
  message("facilitator_synthesis", 1),
];
