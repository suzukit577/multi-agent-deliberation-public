import { useText } from "../language";
import { ExternalLink } from "lucide-react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

import type {
  DecisionOption,
  Evidence,
  IssueResponse,
} from "../domain/deliberation";
import type { AgentRole } from "../domain/runtime";
import { ChallengeContent, SynthesisContent } from "./IssueDrivenResults";
import { RevisionSummary } from "./IssueLedger";

function list(title: string, values: unknown) {
  /** Only render model output as a list after checking that it is an array. */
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

export function EvidenceList({ evidence }: { evidence: Evidence[] }) {
  const t = useText();
  /** Pair each claim with the title and URL of the cited search result. */
  if (!evidence.length)
    return <p className="muted">{t("No sources are available to cite.")}</p>;
  return (
    <div className="evidence-list">
      {evidence.map((item) => (
        <article id={`evidence-${item.id}`} key={item.id}>
          <span>{item.id}</span>
          <div>
            <a href={item.url} target="_blank" rel="noopener noreferrer">
              {item.title}
              <ExternalLink size={13} />
            </a>
            <p>{item.claim}</p>
            {(item.source_domain || item.research_question_ids?.length) && (
              <small>
                {[item.source_domain, ...(item.research_question_ids || [])]
                  .filter(Boolean)
                  .join(" · ")}
              </small>
            )}
          </div>
        </article>
      ))}
    </div>
  );
}

export function OptionGrid({
  options,
  recommendedId,
}: {
  options: DecisionOption[];
  recommendedId?: string;
}) {
  const t = useText();
  /** Give each option the same layout and highlight the recommendation. */
  return (
    <div className="option-grid">
      {options.map((option) => (
        <article
          className={option.id === recommendedId ? "recommended" : ""}
          key={option.id}
        >
          <header>
            <span>{option.id}</span>
            <h4>{option.name}</h4>
            {option.id === recommendedId && <strong>{t("Recommended")}</strong>}
          </header>
          <p>{option.summary}</p>
          {list("Benefits", option.advantages)}
          {list("Drawbacks", option.drawbacks)}
          {list("Conditions", option.conditions)}
          {!!option.evidence_ids.length && (
            <small>
              {t("Evidence:")} {option.evidence_ids.join(", ")}
            </small>
          )}
        </article>
      ))}
    </div>
  );
}

function ResearchContent({ content }: { content: Record<string, unknown> }) {
  const evidence = Array.isArray(content.evidence)
    ? (content.evidence as Evidence[])
    : [];
  const evidenceUrls = new Set(evidence.map((item) => item.url));
  return (
    <>
      <Markdown
        remarkPlugins={[remarkGfm]}
        disallowedElements={["img"]}
        skipHtml
        components={{
          a: ({ href, children }) =>
            href && evidenceUrls.has(href) ? (
              <a href={href} target="_blank" rel="noopener noreferrer">
                {children}
              </a>
            ) : (
              <span>{children}</span>
            ),
        }}
      >
        {String(content.summary || "")}
      </Markdown>
      <EvidenceList evidence={evidence} />
      {list("Research warnings", content.warnings)}
    </>
  );
}

function StrategyContent({ content }: { content: Record<string, unknown> }) {
  const t = useText();
  const options = Array.isArray(content.options)
    ? (content.options as DecisionOption[])
    : [];
  const responses = Array.isArray(content.issue_responses)
    ? (content.issue_responses as IssueResponse[])
    : [];
  const revisions = Array.isArray(content.revision_summary)
    ? (content.revision_summary as string[])
    : [];
  return (
    <>
      {content.status === "fallback" && (
        <p className="agent-output-warning">
          {t("Structured output was unavailable. Showing fallback options.")}
        </p>
      )}
      <OptionGrid
        options={options}
        recommendedId={String(content.recommended_option_id || "")}
      />
      {content.comparison_summary && (
        <p className="summary-text">{String(content.comparison_summary)}</p>
      )}
      <RevisionSummary responses={responses} revisions={revisions} />
    </>
  );
}

function ReviewContent({
  content,
}: {
  content: Array<Record<string, unknown>>;
}) {
  const t = useText();
  return (
    <div className="review-grid">
      {content.map((review) => (
        <article key={String(review.perspective_id)}>
          <header>
            <strong>{String(review.perspective_label)}</strong>
            <span>
              {Array.isArray(review.supported_option_ids)
                ? review.supported_option_ids.join(", ")
                : ""}
            </span>
          </header>
          {review.status === "ok" ? (
            <p>{String(review.assessment || "")}</p>
          ) : (
            <p className="agent-output-warning">
              {t("This expert review is incomplete.")}
            </p>
          )}
          {list("Concerns", review.concerns)}
          {list("Conditions", review.conditions)}
          {list("Evidence gaps", review.evidence_gaps)}
        </article>
      ))}
    </div>
  );
}

export function DeliberationContent({
  role,
  content,
}: {
  role: AgentRole;
  content: unknown;
}) {
  /** Render each role’s structured output in the appropriate decision view. */
  if (
    role === "researcher" &&
    content &&
    typeof content === "object" &&
    !Array.isArray(content)
  )
    return <ResearchContent content={content as Record<string, unknown>} />;
  if (
    (role === "strategist" || role === "strategist_response") &&
    content &&
    typeof content === "object" &&
    !Array.isArray(content)
  )
    return <StrategyContent content={content as Record<string, unknown>} />;
  if (role === "review_panel" && Array.isArray(content))
    return (
      <ReviewContent content={content as Array<Record<string, unknown>>} />
    );
  if (
    role === "challenger" &&
    content &&
    typeof content === "object" &&
    !Array.isArray(content)
  )
    return <ChallengeContent content={content as Record<string, unknown>} />;
  if (
    role === "facilitator_synthesis" &&
    content &&
    typeof content === "object" &&
    !Array.isArray(content)
  )
    return <SynthesisContent content={content} />;
  return <pre className="raw-output">{JSON.stringify(content, null, 2)}</pre>;
}
