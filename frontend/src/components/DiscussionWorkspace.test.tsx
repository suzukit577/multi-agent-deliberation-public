import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { DiscussionView, RuntimeConfig } from "../domain/runtime";
import { DiscussionWorkspace } from "./DiscussionWorkspace";

// Test Workspace transitions independently of live API and SSE timing.
const config: RuntimeConfig = {
  defaults: {
    profile: "standard",
    reasoning_effort: "low",
    model: "gpt-test",
  },
  profiles: {
    standard: {
      label: "Standard",
      description: "Standard discussion",
      reviewer_count: 2,
      min_deliberation_cycles: 2,
      max_deliberation_cycles: 3,
      max_research_passes: 2,
      max_human_continuations: 2,
    },
  },
  openai_models: {
    "gpt-test": {
      label: "Test",
      description: "For tests",
    },
  },
  reasoning_options: { low: "Balanced" },
  perspectives: {
    finance: { label: "Finance", mandate: "Assess the return on investment." },
  },
  examples: {},
  limits: { question: 1200, context: 6000, feedback: 1000 },
};

/** Build a Workspace fixture with research requests, user instructions and replies. */
function discussion(overrides: Partial<DiscussionView> = {}): DiscussionView {
  return {
    id: "discussion-1",
    status: "running",
    state: {
      question: "新規市場へ参入するか",
      model: "gpt-test",
      run_profile: "standard",
      web_search_enabled: true,
      human_directives: [
        {
          id: "H1",
          action: "continue",
          instruction: "費用上限を維持した案に絞る",
          target_issue_ids: ["I1"],
          created_cycle: 1,
        },
      ],
      research_backlog: [
        {
          id: "RQ1",
          question: "市場規模を確認できるか",
          reason: "判断基準の根拠が不足",
          priority: "high",
          status: "pending",
          issue_ids: ["I1"],
          feedback_ids: [],
          evidence_ids: [],
          created_cycle: 1,
          last_research_pass: 0,
        },
      ],
      deliberation_turns: [
        {
          id: "T1",
          cycle: 1,
          speaker: "strategist",
          speaker_label: "Options analyst",
          recipients: ["challenger"],
          kind: "proposal",
          reply_to_ids: [],
          feedback_ids: [],
          issue_ids: [],
          evidence_ids: [],
          content: "限定導入を暫定提案する。",
        },
        {
          id: "T2",
          cycle: 1,
          speaker: "challenger",
          speaker_label: "Critic",
          recipients: ["strategist"],
          kind: "challenge",
          reply_to_ids: ["T1"],
          feedback_ids: [],
          issue_ids: [],
          evidence_ids: [],
          content: "停止条件が定義されていない。",
        },
        {
          id: "T3",
          cycle: 1,
          speaker: "human",
          speaker_label: "You",
          recipients: ["strategist", "facilitator"],
          kind: "human",
          reply_to_ids: ["T2"],
          feedback_ids: [],
          issue_ids: ["I1"],
          evidence_ids: [],
          content: "費用上限を維持した案に絞る。",
        },
      ],
    },
    messages: [],
    interventions: [],
    next_node: null,
    interrupt_value: null,
    active_role: "strategist",
    active_round: 1,
    active_prompt: { system: "役割", user: "Input" },
    active_output: '{"options":[',
    event_cursor: 1,
    error: "",
    metrics_summary: {},
    ...overrides,
  };
}

describe("DiscussionWorkspace", () => {
  it("separates live activity, decision state, and user guidance", () => {
    render(
      <DiscussionWorkspace
        config={config}
        busy={false}
        connected
        discussion={discussion()}
        onBrief={vi.fn()}
        onDecision={vi.fn()}
      />,
    );

    expect(
      screen.getByRole("heading", { name: "Agent discussion" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Decision status" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("complementary", { name: "Current action" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Options analyst is working")).toBeInTheDocument();
    expect(
      screen.getByText(/You can follow live responses and completed results/),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "T1 Options analyst" }),
    ).toHaveAttribute("href", "#turn-T1");
    expect(screen.getByText("Run metrics")).toBeInTheDocument();
    expect(screen.getByText("Research backlog")).toBeInTheDocument();
    expect(screen.getByText("市場規模を確認できるか")).toBeInTheDocument();
    expect(screen.getByText("Issues I1")).toBeInTheDocument();
    expect(
      screen.getByText("Instructions from the reviewer"),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/費用上限を維持した案に絞る/)).toHaveLength(2);
    expect(screen.getByText("Selected issues I1")).toBeInTheDocument();
    expect(screen.getByLabelText("Live agent response")).toHaveTextContent(
      '{"options":[',
    );
  });

  it("distinguishes each reviewer's system instructions from the text supplied to the model", () => {
    render(
      <DiscussionWorkspace
        config={config}
        busy={false}
        connected
        discussion={discussion({
          active_role: "review_panel",
          active_prompt: {
            "Finance system": "あなたは金融担当です。",
            "Finance user": "Compare the costs.",
          },
        })}
        onBrief={vi.fn()}
        onDecision={vi.fn()}
      />,
    );
    expect(
      screen.getByText("Finance — System instructions (Japanese)"),
    ).toBeInTheDocument();
    expect(screen.getByText("あなたは金融担当です。")).toHaveAttribute(
      "lang",
      "ja",
    );
    expect(screen.getByText("Finance — User input")).toBeInTheDocument();
    expect(screen.getByText("Compare the costs.")).toBeInTheDocument();
  });

  it("puts the final human decision in the action rail", () => {
    const option = {
      id: "OPT-1",
      name: "限定導入",
      summary: "対象を限定して開始する",
      advantages: ["初期リスクを抑えられる"],
      drawbacks: ["効果確認に時間がかかる"],
      conditions: ["評価指標を決める"],
      evidence_ids: [],
    };
    const checkpoint = {
      kind: "decision" as const,
      synthesis: {
        recommendation_id: "OPT-1",
        recommendation: "限定導入を推奨する",
        rationale: "リスクと検証速度の均衡がよい",
      },
      options: [option],
      can_continue: true,
      remaining_continuations: 1,
      issues: [],
    };
    render(
      <DiscussionWorkspace
        config={config}
        busy={false}
        connected
        discussion={discussion({
          status: "waiting_decision",
          active_role: null,
          interrupt_value: checkpoint,
          state: {
            question: "新規市場へ参入するか",
            model: "gpt-test",
            run_profile: "standard",
            web_search_enabled: true,
            options: [option],
            synthesis: checkpoint.synthesis,
          },
        })}
        onBrief={vi.fn()}
        onDecision={vi.fn()}
      />,
    );

    expect(screen.getByText("Action required")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Decide how to proceed" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Approve and record/ }),
    ).toHaveAttribute("aria-pressed", "true");
    expect(
      screen.getByRole("button", { name: /Request another round/ }),
    ).toHaveAttribute("aria-pressed", "false");
    expect(
      screen.getByRole("textbox", { name: "Note for the record" }),
    ).toBeInTheDocument();
  });
});
