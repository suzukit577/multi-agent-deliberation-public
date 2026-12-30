import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import App from "./App";

// Stub only the start screen's API contract with fixtures and leave the backend offline.
const runtimeConfig = {
  defaults: {
    profile: "standard",
    reasoning_effort: "low",
    model: "gpt-test",
  },
  profiles: {
    standard: {
      label: "Standard",
      description: "Standard discussion",
      reviewer_count: 3,
      min_deliberation_cycles: 2,
      max_deliberation_cycles: 3,
      max_research_passes: 2,
      max_human_continuations: 2,
    },
    thorough: {
      label: "Extended",
      description: "Extended discussion",
      reviewer_count: 3,
      min_deliberation_cycles: 3,
      max_deliberation_cycles: 4,
      max_research_passes: 3,
      max_human_continuations: 3,
    },
  },
  openai_models: {
    "gpt-test": {
      label: "Balanced",
      description: "test",
    },
  },
  reasoning_options: { none: "Faster", low: "Balanced" },
  perspectives: {
    finance: { label: "Finance", mandate: "Assess the return on investment." },
  },
  examples: { example: { label: "Example", theme: "A fictional decision" } },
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
      await screen.findByRole("heading", {
        name: "What do you need to decide?",
      }),
    ).toBeInTheDocument();
    const start = screen.getByRole("button", { name: /Start discussion/ });
    expect(start).toHaveAccessibleDescription(
      /OpenAI API.*SQLite.*web searches incur charges.*confidential information/,
    );
    fireEvent.click(screen.getByRole("checkbox", { name: /Web search/ }));
    expect(start).toHaveAccessibleDescription(
      /OpenAI API.*Model calls incur charges even with web search off/,
    );
    expect(screen.getByText(/Web search off/)).toBeInTheDocument();
    expect(
      screen.getByRole("option", { name: "Extended" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("textbox", { name: "What do you need to decide?" }),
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

    expect(await screen.findByLabelText("OpenAI model")).toHaveValue(
      "__custom__",
    );
    expect(screen.getByLabelText("Model ID")).toHaveValue("gpt-custom");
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
      error:
        "The server restarted and interrupted this run. Review the saved work and start a new discussion.",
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
      await screen.findByText(
        "The server restarted and interrupted this run. Review the saved work and start a new discussion.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("Failed")).toBeInTheDocument();
  });
});
