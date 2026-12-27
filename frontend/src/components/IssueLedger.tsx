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

// 監査と再開に使う分類値を保ち、台帳上の表示だけを英語にする
const criterionLabels = new Map([
  ["横断", "Cross-cutting"],
  ["未分類", "Unclassified"],
]);

const statusIcons = {
  open: AlertCircle,
  resolved: CheckCircle2,
  accepted_risk: ShieldCheck,
};

/** 現在の重要論点と、その状態遷移・設計監査を安定ID単位で表示する */
export function IssueLedgerView({
  issues,
  audit,
}: {
  issues: DeliberationIssue[];
  audit?: IssueAudit;
}) {
  if (!issues.length && !audit) return null;
  const openCount = issues.filter((item) => item.status === "open").length;
  return (
    <section className="issue-ledger" aria-label="Issue log">
      <header className="content-section-header">
        <div>
          <AlertCircle size={18} />
          <h2>Issue log</h2>
        </div>
        <span>Open {openCount}</span>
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
                      {item.priority}
                    </span>
                    <span className="issue-status">
                      <Icon size={13} />
                      {statusLabels[item.status]}
                    </span>
                  </header>
                  {item.criterion && (
                    <small className="issue-criterion">
                      Criteria:{" "}
                      {criterionLabels.get(item.criterion) ?? item.criterion}
                    </small>
                  )}
                  {item.decision_impact && <p>{item.decision_impact}</p>}
                  {!!item.affected_option_ids?.length && (
                    <small>Option: {item.affected_option_ids.join(", ")}</small>
                  )}
                  {item.resolution && (
                    <div className="issue-resolution">
                      Response: {item.resolution}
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

/** 再設計で各論点へどう応答し、案の何を変えたかを並べる */
export function RevisionSummary({
  responses,
  revisions,
}: {
  responses: IssueResponse[];
  revisions: string[];
}) {
  if (!responses.length && !revisions.length) return null;
  return (
    <section className="revision-summary">
      <header>
        <GitCompareArrows size={16} />
        <h4>Changes since the last round</h4>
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
            {item.change && <small>Change: {item.change}</small>}
          </div>
        </article>
      ))}
    </section>
  );
}

/** Challengerによる既存論点の解消判定を、論点IDと状態で表示する */
export function IssueAssessments({
  assessments,
}: {
  assessments: Array<{
    issue_id: string;
    status: IssueStatus;
    assessment: string;
  }>;
}) {
  if (!assessments.length) return null;
  return (
    <section className="issue-assessments">
      <h4>Issue review</h4>
      {assessments.map((item) => (
        <article key={item.issue_id}>
          <strong>{item.issue_id}</strong>
          <span>{statusLabels[item.status]}</span>
          <p>{item.assessment}</p>
        </article>
      ))}
    </section>
  );
}
