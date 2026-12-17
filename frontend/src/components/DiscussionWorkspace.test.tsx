import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { DiscussionView, RuntimeConfig } from "../domain/runtime";
import { DiscussionWorkspace } from "./DiscussionWorkspace";

// Workspace単体で状態遷移を検証し、実APIやSSEのタイミングへ依存させない
const config: RuntimeConfig = {
  defaults: {
    profile: "standard",
    reasoning_effort: "low",
    model: "gpt-test",
  },
  profiles: {
    standard: {
      label: "標準",
      description: "標準実行",
      reviewer_count: 2,
      min_deliberation_cycles: 2,
      max_deliberation_cycles: 3,
      max_research_passes: 2,
      max_human_continuations: 2,
    },
  },
  openai_models: {
    "gpt-test": {
      label: "テスト",
      description: "テスト用",
    },
  },
  reasoning_options: { low: "バランス" },
  perspectives: {
    finance: { label: "財務", mandate: "投資対効果を検証" },
  },
  examples: {},
  limits: { question: 1200, context: 6000, feedback: 1000 },
};

/** 調査要求、人間の指示、返信関係を含むWorkspace用fixtureを返す */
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
          speaker_label: "選択肢設計",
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
          speaker_label: "反証担当",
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
          speaker_label: "あなた",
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
    active_prompt: { system: "役割", user: "入力" },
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
      screen.getByRole("heading", { name: "エージェントの議論" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "判断状態" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("complementary", { name: "現在の操作" }),
    ).toBeInTheDocument();
    expect(screen.getByText("選択肢設計が処理中です")).toBeInTheDocument();
    expect(
      screen.getByText(/入力は不要です。生成中の応答と確定結果/),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "T1 選択肢設計" })).toHaveAttribute(
      "href",
      "#turn-T1",
    );
    expect(screen.getByText("実行メトリクス")).toBeInTheDocument();
    expect(screen.getByText("調査バックログ")).toBeInTheDocument();
    expect(screen.getByText("市場規模を確認できるか")).toBeInTheDocument();
    expect(screen.getByText("論点 I1")).toBeInTheDocument();
    expect(screen.getByText("人間の指示履歴")).toBeInTheDocument();
    expect(screen.getAllByText(/費用上限を維持した案に絞る/)).toHaveLength(2);
    expect(screen.getByText("対象論点 I1")).toBeInTheDocument();
    expect(screen.getByLabelText("生成中のエージェント応答")).toHaveTextContent(
      '{"options":[',
    );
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

    expect(screen.getByText("操作が必要")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "推奨案の判断が必要です" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /承認して記録する/ }),
    ).toHaveAttribute("aria-pressed", "true");
    expect(
      screen.getByRole("button", { name: /追加検討する/ }),
    ).toHaveAttribute("aria-pressed", "false");
    expect(
      screen.getByRole("textbox", { name: "最終記録への補足" }),
    ).toBeInTheDocument();
  });
});
