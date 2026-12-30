import { useText } from "../language";
import type { IssueStatus, Synthesis } from "../domain/deliberation";
import { IssueAssessments, IssueLedgerView } from "./IssueLedger";

function list(title: string, values: unknown) {
  /** Omit empty values when listing an issue’s details. */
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

/** Pair the critique with the assessment of each previously raised issue. */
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
        {list("Points of agreement", content.valid_points)}
        {list("Major objections", content.critical_challenges)}
        {list("Untested assumptions", content.unverified_assumptions)}
        {list("Missing evidence", content.missing_evidence)}
        {list("Failure scenarios", content.failure_scenarios)}
        {list("Requested revisions", content.revision_requests)}
      </div>
    </>
  );
}

/** Show the recommendation alongside the issue log at that point in time. */
export function SynthesisContent({ content }: { content: unknown }) {
  const t = useText();
  const synthesis = content as Synthesis;
  return (
    <div className="synthesis-content">
      <span className="eyebrow">
        {t("Recommendation")} {synthesis.recommendation_id}
      </span>
      <h3>{synthesis.recommendation}</h3>
      <p>{synthesis.rationale}</p>
      <div className="structured-columns">
        {list("Agreement", synthesis.agreements)}
        {list("Trade-offs", synthesis.tradeoffs)}
        {list("Open questions", synthesis.open_questions)}
      </div>
      <IssueLedgerView
        issues={synthesis.issue_ledger || []}
        audit={synthesis.issue_audit}
      />
    </div>
  );
}
