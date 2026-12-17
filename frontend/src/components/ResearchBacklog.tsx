import { CheckCircle2, CircleDashed, SearchX } from "lucide-react";

import type { ResearchRequest } from "../domain/deliberation";

const statusLabels: Record<ResearchRequest["status"], string> = {
  pending: "Awaiting research",
  answered: "Verified",
  unresolved: "Unverified",
};

const statusIcons = {
  pending: CircleDashed,
  answered: CheckCircle2,
  unresolved: SearchX,
};

/** IDだけでは意味が曖昧なため、参照先の種別を付けて短い表示列へ変換する */
function relatedReferences(item: ResearchRequest): string[] {
  return [
    ...item.issue_ids.map((id) => `Issues ${id}`),
    ...item.feedback_ids.map((id) => `Finding ${id}`),
    ...item.evidence_ids.map((id) => `Evidence ${id}`),
  ];
}

/** 調査要求とEvidenceの対応を、論点台帳とは分離した状態一覧として表示する */
export function ResearchBacklogView({
  requests,
}: {
  requests: ResearchRequest[];
}) {
  if (!requests.length) return null;
  const pendingCount = requests.filter(
    (item) => item.status === "pending",
  ).length;
  return (
    <section className="research-backlog">
      <header className="content-section-header">
        <div>
          <CircleDashed size={16} />
          <h2>Research backlog</h2>
        </div>
        <span>Awaiting research {pendingCount}</span>
      </header>
      <div className="research-backlog-list">
        {requests.map((item) => {
          const Icon = statusIcons[item.status];
          return (
            <article
              id={`research-${item.id}`}
              className={`research-row research-${item.status}`}
              key={item.id}
            >
              <span className="research-id" title={item.id}>
                {item.id}
              </span>
              <div>
                <header>
                  <h3>{item.question}</h3>
                  <span className="research-status">
                    <Icon size={12} />
                    {statusLabels[item.status]}
                  </span>
                </header>
                {item.reason && <p>{item.reason}</p>}
                <small>
                  {relatedReferences(item).join(" · ") || "No related IDs"}
                </small>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
