import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { DeliberationContent } from "./DeliberationContent";

describe("DeliberationContent", () => {
  it("allows only stored evidence links from model-authored Markdown", () => {
    /** Disable arbitrary links in untrusted summaries and allow navigation only to validated evidence. */
    render(
      <DeliberationContent
        role="researcher"
        content={{
          summary:
            "調査結果です ![tracking](https://attacker.example/collect) [未登録](https://attacker.example) [出典](https://example.com)",
          evidence: [
            {
              id: "E1",
              title: "出典",
              url: "https://example.com",
              claim: "Verified",
              research_pass: 1,
            },
          ],
        }}
      />,
    );

    expect(screen.queryByRole("img")).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "未登録" }),
    ).not.toBeInTheDocument();
    const evidenceLinks = screen.getAllByRole("link", { name: "出典" });
    expect(evidenceLinks).toHaveLength(2);
    for (const link of evidenceLinks) {
      expect(link).toHaveAttribute("href", "https://example.com");
      expect(link).toHaveAttribute("rel", "noopener noreferrer");
    }
  });
});
