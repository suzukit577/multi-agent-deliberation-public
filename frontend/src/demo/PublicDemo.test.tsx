import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { PublicDemo } from "./PublicDemo";

beforeEach(() => {
  // Test中の自動遷移を止め、ユーザー操作だけで状態を検証する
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
  it("動きの抑制を指定した場合は自動で進まない", () => {
    vi.useFakeTimers();
    const { container } = render(<PublicDemo />);
    act(() => vi.advanceTimersByTime(6500));
    expect(container.querySelector("[data-demo-stage]")).toHaveAttribute(
      "data-demo-stage",
      "brief",
    );
  });

  it.each(["focus", "pointer"] as const)(
    "自動再生中の%s操作で現在の段階を保つ",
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

  // 完成画面全体を描画するため、並列実行時のCI負荷だけを個別に許容する
  it("固定fixtureだけで議論と最終記録を表示する", () => {
    const fetch = vi.fn();
    vi.stubGlobal("fetch", fetch);
    render(<PublicDemo />);

    expect(screen.getByText(/完全に架空の固定データ/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "議論" }));
    expect(screen.getByText("反証担当が処理中です")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "最終記録" }));
    expect(
      screen.getByRole("heading", { name: "夜間オンライン相談枠の導入判断" }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Markdown" }),
    ).not.toBeInTheDocument();
    expect(fetch).not.toHaveBeenCalled();
  }, 10_000);
});
