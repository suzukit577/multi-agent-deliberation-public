import { describe, expect, it } from "vitest";

import type { AgentMessage, DiscussionView } from "./domain/runtime";
import { messagesByRound, progressFor } from "./utils";

function message(role: AgentMessage["role"], round: number): AgentMessage {
  /** Supply minimal shared values for turn fields unrelated to grouping. */
  return {
    role,
    round,
    content: "",
    elapsed: 0,
    metrics: {
      prompt_tokens: 0,
      cached_tokens: 0,
      eval_tokens: 0,
      llm_call_ms: 0,
      response_status: "",
      incomplete_reason: "",
      output_incomplete: false,
      structured_ok: true,
      call_count: 1,
      structured_failures: 0,
      incomplete_outputs: 0,
    },
    input_prompt: {},
  };
}

function view(status: DiscussionView["status"]): DiscussionView {
  /** Build a DiscussionView with only the state changes relevant to progress. */
  return {
    id: "test",
    status,
    state: { human_continuations: 0, max_human_continuations: 2 },
    messages: [],
    interventions: [],
    next_node: null,
    interrupt_value: null,
    active_role: null,
    active_round: 0,
    active_prompt: {},
    active_output: "",
    event_cursor: 0,
    error: "",
    metrics_summary: {},
  };
}

describe("messagesByRound", () => {
  it("keeps discussion agents grouped and excludes setup/report agents", () => {
    const grouped = messagesByRound([
      message("facilitator_brief", 0),
      message("researcher", 1),
      message("strategist", 1),
      message("decision_editor", 1),
      message("researcher", 2),
    ]);

    expect([...grouped.keys()]).toEqual([1, 2]);
    expect(grouped.get(1)?.map((item) => item.role)).toEqual([
      "researcher",
      "strategist",
    ]);
  });
});

describe("progressFor", () => {
  it("reserves final progress for an actually completed report", () => {
    expect(progressFor(view("running"))).toBeLessThan(100);
    expect(progressFor(view("complete"))).toBe(100);
  });
});
