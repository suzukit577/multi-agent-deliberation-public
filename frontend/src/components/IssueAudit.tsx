import { CheckCircle2, ListChecks, TriangleAlert } from "lucide-react";

import type { IssueAudit } from "../domain/deliberation";

const coverageLabels = {
  tracked: "Issues found",
  clear: "No material issues",
  uncertain: "Review needed",
};

/** 警告がある種類だけを表示し、問題のない監査結果を冗長にしない */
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

/** 判断基準に対する論点の抜け、重複、曖昧さの監査結果を表示する */
export function IssueAuditView({ audit }: { audit?: IssueAudit }) {
  if (!audit?.criterion_coverage?.length) return null;
  const ready = audit.status === "ready";
  const StatusIcon = ready ? CheckCircle2 : TriangleAlert;
  return (
    <details className="issue-audit">
      <summary>
        <span>
          <ListChecks size={15} />
          Missing or overlapping issues
        </span>
        <strong className={ready ? "audit-ready" : "audit-review"}>
          <StatusIcon size={13} />
          {ready ? "No audit concerns" : "Review needed"}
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
                <small>Related issues: {item.issue_ids.join(", ")}</small>
              )}
            </article>
          ))}
        </div>
        <WarningList title="Possible overlap" values={audit.overlap_warnings} />
        <WarningList
          title="Ambiguous wording"
          values={audit.clarity_warnings}
        />
      </div>
    </details>
  );
}
