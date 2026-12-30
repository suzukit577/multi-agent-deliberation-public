import { useText } from "../language";
import {
  AlertCircle,
  CheckCircle2,
  GitCompareArrows,
  ShieldCheck,
} from "lucide-react";

import type {
  DeliberationIssue,
  IssueAudit,
  IssueResponse,
  IssueStatus,
} from "../domain/deliberation";
import { IssueAuditView } from "./IssueAudit";

const statusLabels: Record<IssueStatus, string> = {
  open: "Open",
  resolved: "Resolved",
  accepted_risk: "Risk accepted",
};

// Translate labels only. Keep the stored categories for audits and session recovery.
const criterionLabels = new Map([
  ["横断", "Cross-cutting"],
  ["未分類", "Unclassified"],
]);

const statusIcons = {
  open: AlertCircle,
  resolved: CheckCircle2,
  accepted_risk: ShieldCheck,
};

/** Track each issue, its status changes and the design audit by stable ID. */
export function IssueLedgerView({
  issues,
  audit,
}: {
  issues: DeliberationIssue[];
  audit?: IssueAudit;
}) {
  const t = useText();
  if (!issues.length && !audit) return null;
  const openCount = issues.filter((item) => item.status === "open").length;
  return (
    <section className="issue-ledger" aria-label={t("Issue log")}>
      <header className="content-section-header">
        <div>
          <AlertCircle size={18} />
          <h2>{t("Issue log")}</h2>
        </div>
        <span>
          {t("Open")} {openCount}
        </span>
      </header>
      {!!issues.length && (
        <div className="issue-ledger-list">
          {issues.map((item) => {
            const Icon = statusIcons[item.status];
            return (
              <article
                id={`issue-${item.id}`}
                className={`issue-row issue-${item.status}`}
                key={item.id}
              >
                <div className="issue-id">{item.id}</div>
                <div className="issue-body">
                  <header>
                    <h3>{item.issue}</h3>
                    <span
                      className={`issue-priority priority-${item.priority}`}
                    >
                      {t(item.priority)}
                    </span>
                    <span className="issue-status">
                      <Icon size={13} />
                      {t(statusLabels[item.status])}
                    </span>
                  </header>
                  {item.criterion && (
                    <small className="issue-criterion">
                      {t("Criteria:")}{" "}
                      {criterionLabels.has(item.criterion)
                        ? t(criterionLabels.get(item.criterion)!)
                        : item.criterion}
                    </small>
                  )}
                  {item.decision_impact && <p>{item.decision_impact}</p>}
                  {!!item.affected_option_ids?.length && (
                    <small>
                      {t("Option:")} {item.affected_option_ids.join(", ")}
                    </small>
                  )}
                  {item.resolution && (
                    <div className="issue-resolution">
                      {t("Response:")} {item.resolution}
                    </div>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      )}
      <IssueAuditView audit={audit} />
    </section>
  );
}

/** Show how each issue was addressed and what changed in the proposal. */
export function RevisionSummary({
  responses,
  revisions,
}: {
  responses: IssueResponse[];
  revisions: string[];
}) {
  const t = useText();
  if (!responses.length && !revisions.length) return null;
  return (
    <section className="revision-summary">
      <header>
        <GitCompareArrows size={16} />
        <h4>{t("Changes since the last round")}</h4>
      </header>
      {!!revisions.length && (
        <ul>
          {revisions.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      )}
      {responses.map((item) => (
        <article key={item.issue_id}>
          <strong>{item.issue_id}</strong>
          <div>
            <p>{item.response}</p>
            {item.change && (
              <small>
                {t("Change:")} {item.change}
              </small>
            )}
          </div>
        </article>
      ))}
    </section>
  );
}

/** Identify the issue and show the critic’s resolution assessment. */
export function IssueAssessments({
  assessments,
}: {
  assessments: Array<{
    issue_id: string;
    status: IssueStatus;
    assessment: string;
  }>;
}) {
  const t = useText();
  if (!assessments.length) return null;
  return (
    <section className="issue-assessments">
      <h4>{t("Issue review")}</h4>
      {assessments.map((item) => (
        <article key={item.issue_id}>
          <strong>{item.issue_id}</strong>
          <span>{t(statusLabels[item.status])}</span>
          <p>{item.assessment}</p>
        </article>
      ))}
    </section>
  );
}
