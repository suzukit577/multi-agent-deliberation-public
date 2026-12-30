import { useText } from "../language";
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

/** Include the reference type so the reader can distinguish similar IDs. */
function relatedReferences(item: ResearchRequest): string[] {
  return [
    ...item.issue_ids.map((id) => `Issues ${id}`),
    ...item.feedback_ids.map((id) => `Finding ${id}`),
    ...item.evidence_ids.map((id) => `Evidence ${id}`),
  ];
}

/** Keep research requests and their supporting evidence separate from the issue log. */
export function ResearchBacklogView({
  requests,
}: {
  requests: ResearchRequest[];
}) {
  const t = useText();
  if (!requests.length) return null;
  const pendingCount = requests.filter(
    (item) => item.status === "pending",
  ).length;
  return (
    <section className="research-backlog">
      <header className="content-section-header">
        <div>
          <CircleDashed size={16} />
          <h2>{t("Research backlog")}</h2>
        </div>
        <span>
          {t("Awaiting research")} {pendingCount}
        </span>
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
                  {relatedReferences(item).join(" · ") || t("No related IDs")}
                </small>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
