import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { DeliberationIssue, IssueAudit } from "../domain/deliberation";
import { IssueLedgerView, RevisionSummary } from "./IssueLedger";

const issues: DeliberationIssue[] = [
  {
    id: "I1",
    criterion: "実現可能性",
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
      criterion: "実現可能性",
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
    /** 現在の論点状態を色だけに依存せず、文字情報でも判別できることを保護する */
    render(<IssueLedgerView issues={issues} audit={audit} />);

    expect(screen.getByText("未解決 1件")).toBeInTheDocument();
    expect(screen.getByText("I1")).toBeInTheDocument();
    expect(screen.getByText("判断基準: 実現可能性")).toBeInTheDocument();
    expect(screen.getByText("解決")).toBeInTheDocument();
    expect(screen.getByText(/30日後の評価基準/)).toBeInTheDocument();
    expect(screen.getByText("論点の抜け・重複チェック")).toBeInTheDocument();
    expect(screen.getByText("監査上の懸念なし")).toBeInTheDocument();
    expect(screen.getByText("関連論点: I1")).toBeInTheDocument();
  });

  it("shows issue-specific responses and proposal changes", () => {
    /** 再設計結果が一般的な要約へ埋もれず、論点IDと変更内容で追跡できることを保護する */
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

    expect(screen.getByText("前回からの変更")).toBeInTheDocument();
    expect(screen.getByText("I1")).toBeInTheDocument();
    expect(screen.getByText(/O1の成立条件/)).toBeInTheDocument();
  });
});
