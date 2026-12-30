import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { PublicDemo } from "./PublicDemo";

beforeEach(() => {
  // Disable automatic transitions so the test controls state through user actions.
  vi.stubGlobal(
    "matchMedia",
    vi.fn(() => ({ matches: true })),
  );
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("PublicDemo", () => {
  it("keeps the initial stage when reduced motion is enabled", () => {
    vi.useFakeTimers();
    const { container } = render(<PublicDemo />);
    act(() => vi.advanceTimersByTime(6500));
    expect(container.querySelector("[data-demo-stage]")).toHaveAttribute(
      "data-demo-stage",
      "brief",
    );
  });

  it.each(["focus", "pointer"] as const)(
    "pauses playback at the current stage on %s interaction",
    (interaction) => {
      vi.useFakeTimers();
      vi.stubGlobal("matchMedia", () => ({ matches: false }));
      const { container } = render(<PublicDemo />);
      act(() => vi.advanceTimersByTime(6500));
      const workspace = container.querySelector<HTMLElement>(
        '[data-demo-stage="deliberation"]',
      )!;
      expect(workspace).toBeInTheDocument();
      if (interaction === "focus") {
        fireEvent.focusIn(
          workspace.querySelector("summary, textarea, input, button")!,
        );
      } else {
        fireEvent.pointerDown(workspace);
      }
      act(() => vi.advanceTimersByTime(6500));
      expect(workspace).toBeInTheDocument();
    },
  );

  // Allow extra time for this full-screen render on parallel CI workers.
  it("displays the discussion and final record from fixtures", () => {
    const fetch = vi.fn();
    vi.stubGlobal("fetch", fetch);
    render(<PublicDemo />);

    expect(
      screen.getByText(/This scripted example uses fictional data/),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Discussion" }));
    expect(screen.getByText("Critic is working")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Final record" }));
    expect(
      screen.getByRole("heading", {
        name: "Should we offer evening consultations online?",
      }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Markdown" }),
    ).not.toBeInTheDocument();
    expect(fetch).not.toHaveBeenCalled();
  }, 10_000);
});
