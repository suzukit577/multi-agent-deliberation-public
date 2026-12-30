import { useText } from "../language";
import { CheckCircle2, ListChecks, TriangleAlert } from "lucide-react";

import type { IssueAudit } from "../domain/deliberation";

const coverageLabels = {
  tracked: "Issues found",
  clear: "No material issues",
  uncertain: "Review needed",
};

/** Show only audit categories with warnings. */
function WarningList({ title, values }: { title: string; values: string[] }) {
  if (!values.length) return null;
  return (
    <section className="issue-audit-warnings">
      <h4>{title}</h4>
      <ul>
        {values.map((value) => (
          <li key={value}>{value}</li>
        ))}
      </ul>
    </section>
  );
}

/** Show omissions, overlap and ambiguity against the decision criteria. */
export function IssueAuditView({ audit }: { audit?: IssueAudit }) {
  const t = useText();
  if (!audit?.criterion_coverage?.length) return null;
  const ready = audit.status === "ready";
  const StatusIcon = ready ? CheckCircle2 : TriangleAlert;
  return (
    <details className="issue-audit">
      <summary>
        <span>
          <ListChecks size={15} />
          {t("Missing or overlapping issues")}
        </span>
        <strong className={ready ? "audit-ready" : "audit-review"}>
          <StatusIcon size={13} />
          {ready ? t("No audit concerns") : t("Review needed")}
        </strong>
      </summary>
      <div className="issue-audit-body">
        <div className="criterion-coverage">
          {audit.criterion_coverage.map((item) => (
            <article key={item.criterion}>
              <div>
                <strong>{item.criterion}</strong>
                <span className={`coverage-${item.status}`}>
                  {coverageLabels[item.status]}
                </span>
              </div>
              {item.assessment && <p>{item.assessment}</p>}
              {!!item.issue_ids.length && (
                <small>
                  {t("Related issues:")} {item.issue_ids.join(", ")}
                </small>
              )}
            </article>
          ))}
        </div>
        <WarningList
          title={t("Possible overlap")}
          values={audit.overlap_warnings}
        />
        <WarningList
          title={t("Ambiguous wording")}
          values={audit.clarity_warnings}
        />
      </div>
    </details>
  );
}
