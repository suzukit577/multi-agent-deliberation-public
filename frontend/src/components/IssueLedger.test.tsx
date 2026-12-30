import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { DeliberationIssue, IssueAudit } from "../domain/deliberation";
import { IssueLedgerView, RevisionSummary } from "./IssueLedger";

const issues: DeliberationIssue[] = [
  {
    id: "I1",
    criterion: "Feasibility",
    issue: "運用責任者が未定",
    decision_impact: "実施可否に影響する",
    priority: "high",
    status: "open",
    raised_by: "Operations",
    affected_option_ids: ["O1"],
    resolution: "",
    evidence_ids: [],
    created_cycle: 1,
    updated_cycle: 1,
  },
  {
    id: "I2",
    criterion: "主要リスク",
    issue: "停止条件が必要",
    decision_impact: "損失範囲に影響する",
    priority: "medium",
    status: "resolved",
    raised_by: "Risk",
    affected_option_ids: ["O2"],
    resolution: "30日後の評価基準を追加した",
    evidence_ids: [],
    created_cycle: 1,
    updated_cycle: 2,
  },
];

const audit: IssueAudit = {
  status: "ready",
  criterion_coverage: [
    {
      criterion: "Feasibility",
      status: "tracked",
      assessment: "責任者の決定を追跡中",
      issue_ids: ["I1"],
    },
    {
      criterion: "期待効果",
      status: "clear",
      assessment: "選択肢間で比較済み",
      issue_ids: [],
    },
  ],
  overlap_warnings: [],
  clarity_warnings: [],
};

describe("IssueLedgerView", () => {
  it("shows stable IDs, current status, and resolution", () => {
    /** Ensure text identifies the issue status even without color. */
    render(<IssueLedgerView issues={issues} audit={audit} />);

    expect(screen.getByText("Open 1")).toBeInTheDocument();
    expect(screen.getByText("I1")).toBeInTheDocument();
    expect(screen.getByText("Criteria: Feasibility")).toBeInTheDocument();
    expect(screen.getByText("Resolved")).toBeInTheDocument();
    expect(screen.getByText(/30日後の評価基準/)).toBeInTheDocument();
    expect(
      screen.getByText("Missing or overlapping issues"),
    ).toBeInTheDocument();
    expect(screen.getByText("No audit concerns")).toBeInTheDocument();
    expect(screen.getByText("Related issues: I1")).toBeInTheDocument();
  });

  it("labels reserved issue classifications and preserves custom criteria", () => {
    render(
      <IssueLedgerView
        issues={["横断", "未分類", "主要リスク"].map((criterion, index) => ({
          ...issues[0],
          id: `I${index + 1}`,
          criterion,
        }))}
      />,
    );
    expect(screen.getByText("Criteria: Cross-cutting")).toBeInTheDocument();
    expect(screen.getByText("Criteria: Unclassified")).toBeInTheDocument();
    expect(screen.getByText("Criteria: 主要リスク")).toBeInTheDocument();
  });

  it("shows issue-specific responses and proposal changes", () => {
    /** Keep revisions traceable by issue ID and change details alongside summaries. */
    render(
      <RevisionSummary
        revisions={["責任者を運用部長へ変更"]}
        responses={[
          {
            issue_id: "I1",
            response: "責任者を明示した",
            change: "O1の成立条件を更新",
            affected_option_ids: ["O1"],
          },
        ]}
      />,
    );

    expect(
      screen.getByText("Changes since the last round"),
    ).toBeInTheDocument();
    expect(screen.getByText("I1")).toBeInTheDocument();
    expect(screen.getByText(/O1の成立条件/)).toBeInTheDocument();
  });
});
