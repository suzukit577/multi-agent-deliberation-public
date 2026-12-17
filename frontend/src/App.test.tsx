import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import App from "./App";

// 実backendを起動せず、開始画面が依存するAPI契約だけを固定fixtureで再現する
const runtimeConfig = {
  defaults: {
    profile: "standard",
    reasoning_effort: "low",
    model: "gpt-test",
  },
  profiles: {
    standard: {
      label: "標準",
      description: "標準実行",
      reviewer_count: 3,
      min_deliberation_cycles: 2,
      max_deliberation_cycles: 3,
      max_research_passes: 2,
      max_human_continuations: 2,
    },
    thorough: {
      label: "詳細",
      description: "詳細実行",
      reviewer_count: 3,
      min_deliberation_cycles: 3,
      max_deliberation_cycles: 4,
      max_research_passes: 3,
      max_human_continuations: 3,
    },
  },
  openai_models: {
    "gpt-test": {
      label: "バランス",
      description: "test",
    },
  },
  reasoning_options: { none: "速度優先", low: "バランス" },
  perspectives: {
    finance: { label: "Finance", mandate: "投資対効果を検証" },
  },
  examples: { example: { label: "例題", theme: "検討テーマ" } },
  limits: { question: 1200, context: 6000, feedback: 1000 },
};

afterEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();
  window.history.replaceState(null, "", "/");
});

describe("App", () => {
  it("renders the usable start form after loading runtime configuration", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          new Response(JSON.stringify(runtimeConfig), { status: 200 }),
        ),
    );

    render(<App />);

    expect(
      await screen.findByRole("heading", { name: "何を決めますか？" }),
    ).toBeInTheDocument();
    const start = screen.getByRole("button", { name: /検討を始める/ });
    expect(start).toHaveAccessibleDescription(
      /OpenAI API.*SQLite.*Web検索には料金.*機密情報/,
    );
    fireEvent.click(screen.getByRole("checkbox", { name: /Web検索/ }));
    expect(start).toHaveAccessibleDescription(
      /OpenAI API.*Web検索をオフにしてもモデルの利用料/,
    );
    expect(screen.getByText(/Web検索なし/)).toBeInTheDocument();
    expect(screen.getByRole("option", { name: "詳細" })).toBeInTheDocument();
    expect(
      screen.getByRole("textbox", { name: "何を決めますか？" }),
    ).toBeInTheDocument();
  });

  it("shows a configured model outside the presets as a custom model", async () => {
    const customConfig = {
      ...runtimeConfig,
      defaults: { ...runtimeConfig.defaults, model: "gpt-custom" },
    };
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          new Response(JSON.stringify(customConfig), { status: 200 }),
        ),
    );

    render(<App />);

    expect(await screen.findByLabelText("OpenAIモデル")).toHaveValue(
      "__custom__",
    );
    expect(screen.getByLabelText("モデルID")).toHaveValue("gpt-custom");
  });

  it("restores a terminal discussion from the local URL", async () => {
    window.history.replaceState(null, "", "/?discussion=restored-discussion");
    const restoredDiscussion = {
      id: "restored-discussion",
      status: "failed",
      state: null,
      messages: [],
      interventions: [],
      next_node: null,
      interrupt_value: null,
      active_role: null,
      active_round: 0,
      active_prompt: {},
      active_output: "",
      event_cursor: 4,
      error: "サーバー再起動により実行が中断されました。",
      metrics_summary: {},
    };
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) => {
        const payload = String(input).endsWith("/config")
          ? runtimeConfig
          : restoredDiscussion;
        return Promise.resolve(
          new Response(JSON.stringify(payload), { status: 200 }),
        );
      }),
    );

    render(<App />);

    expect(
      await screen.findByText("サーバー再起動により実行が中断されました。"),
    ).toBeInTheDocument();
    expect(screen.getByText("失敗")).toBeInTheDocument();
  });
});
