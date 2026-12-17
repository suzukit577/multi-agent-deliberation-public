import type { IssueStatus, Synthesis } from "../domain/deliberation";
import { IssueAssessments, IssueLedgerView } from "./IssueLedger";

function list(title: string, values: unknown) {
  /** 論点関連の配列を、空値を除いて意味付きリストとして表示する */
  if (!Array.isArray(values) || !values.length) return null;
  return (
    <section>
      <h4>{title}</h4>
      <ul>
        {values.map((item) => (
          <li key={String(item)}>{String(item)}</li>
        ))}
      </ul>
    </section>
  );
}

/** Challengerの反証と、既存論点ごとの解消判定を同じ出力内で表示する */
export function ChallengeContent({
  content,
}: {
  content: Record<string, unknown>;
}) {
  const assessments = Array.isArray(content.issue_assessments)
    ? (content.issue_assessments as Array<{
        issue_id: string;
        status: IssueStatus;
        assessment: string;
      }>)
    : [];
  return (
    <>
      <IssueAssessments assessments={assessments} />
      <div className="structured-columns">
        {list("妥当な点", content.valid_points)}
        {list("重大な反論", content.critical_challenges)}
        {list("未検証前提", content.unverified_assumptions)}
        {list("根拠不足", content.missing_evidence)}
        {list("失敗シナリオ", content.failure_scenarios)}
        {list("修正要求", content.revision_requests)}
      </div>
    </>
  );
}

/** Facilitatorの推奨と、その時点の論点台帳snapshotをまとめて表示する */
export function SynthesisContent({ content }: { content: unknown }) {
  const synthesis = content as Synthesis;
  return (
    <div className="synthesis-content">
      <span className="eyebrow">推奨案 {synthesis.recommendation_id}</span>
      <h3>{synthesis.recommendation}</h3>
      <p>{synthesis.rationale}</p>
      <div className="structured-columns">
        {list("合意", synthesis.agreements)}
        {list("トレードオフ", synthesis.tradeoffs)}
        {list("未解決事項", synthesis.open_questions)}
      </div>
      <IssueLedgerView
        issues={synthesis.issue_ledger || []}
        audit={synthesis.issue_audit}
      />
    </div>
  );
}
