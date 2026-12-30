import { useText } from "../language";
import { BookOpenCheck, CircleHelp, FileSearch } from "lucide-react";

import type { DiscussionView, RuntimeConfig } from "../domain/runtime";
import { BriefSummary } from "./BriefSummary";
import { EvidenceList, OptionGrid } from "./DeliberationContent";
import { HumanDirectiveHistory } from "./HumanDirectiveHistory";
import { IssueLedgerView } from "./IssueLedger";
import { ResearchBacklogView } from "./ResearchBacklog";

/** Expose the current options before the final review. */
function DecisionSnapshot({ discussion }: { discussion: DiscussionView }) {
  const t = useText();
  const state = discussion.state;
  if (!state?.options?.length) return null;
  return (
    <details className="decision-snapshot state-disclosure">
      <summary>
        {t("Current options (")}
        {state.options.length})
      </summary>
      <OptionGrid
        options={state.options}
        recommendedId={state.synthesis?.recommendation_id}
      />
    </details>
  );
}

/** Summarize the recommendation and the count of open issues before the details. */
function DecisionPulse({ discussion }: { discussion: DiscussionView }) {
  const t = useText();
  const state = discussion.state;
  const synthesis = state?.synthesis;
  const issues = state?.issue_ledger || [];
  if (!synthesis?.recommendation) return null;
  return (
    <section className="decision-pulse">
      <span className="eyebrow">{t("Current recommendation")}</span>
      <h3>{synthesis.recommendation}</h3>
      {synthesis.rationale && <p>{synthesis.rationale}</p>}
      <div className="decision-pulse-facts">
        <span>
          {t("Options")} {state?.options?.length || 0}
        </span>
        <span>
          {t("Open")} {issues.filter((item) => item.status === "open").length}
        </span>
        <span>
          {t("Evidence")} {state?.evidence?.length || 0}
        </span>
      </div>
    </section>
  );
}

/** Reveal the brief, issues, research and options in order of priority. */
export function DecisionStatePanel({
  discussion,
  config,
}: {
  discussion: DiscussionView;
  config: RuntimeConfig;
}) {
  const t = useText();
  const state = discussion.state;
  const issues = state?.issue_ledger || [];
  const openCount = issues.filter((item) => item.status === "open").length;
  const hasState = Boolean(
    (state?.brief && discussion.status !== "waiting_brief") ||
    state?.human_directives?.length ||
    issues.length ||
    state?.research_backlog?.length ||
    state?.issue_audit ||
    state?.options?.length,
  );

  return (
    <section className="workspace-column workspace-decision-state">
      <header className="workspace-column-header">
        <div>
          <BookOpenCheck size={18} />
          <h2>{t("Decision status")}</h2>
        </div>
        <span>
          {t("Open")} {openCount}
        </span>
      </header>
      <div className="workspace-column-body">
        <DecisionPulse discussion={discussion} />
        <DecisionSnapshot discussion={discussion} />
        <HumanDirectiveHistory directives={state?.human_directives || []} />
        {(issues.length > 0 || state?.issue_audit) && (
          <details className="state-disclosure">
            <summary>
              <span>
                <CircleHelp size={16} />
                {t("Issues and audit")}
              </span>
              <small>
                {t("Open")} {openCount}
              </small>
            </summary>
            <IssueLedgerView issues={issues} audit={state?.issue_audit} />
          </details>
        )}
        {!!(state?.research_backlog?.length || state?.evidence?.length) && (
          <details className="state-disclosure">
            <summary>
              <span>
                <FileSearch size={16} />
                {t("Research and evidence")}
              </span>
              <small>
                {t("Evidence")} {state?.evidence?.length || 0}
              </small>
            </summary>
            <ResearchBacklogView requests={state?.research_backlog || []} />
            {!!state?.evidence?.length && (
              <div className="state-evidence">
                <EvidenceList evidence={state.evidence} />
              </div>
            )}
          </details>
        )}
        {state?.brief && discussion.status !== "waiting_brief" && (
          <BriefSummary brief={state.brief} config={config} />
        )}
        {!hasState && (
          <div className="workspace-empty-state">
            {t("Confirm the brief to see issues and options here.")}
          </div>
        )}
      </div>
    </section>
  );
}
