import { BookOpenCheck, CircleHelp, FileSearch } from "lucide-react";

import type { DiscussionView, RuntimeConfig } from "../domain/runtime";
import { BriefSummary } from "./BriefSummary";
import { EvidenceList, OptionGrid } from "./DeliberationContent";
import { HumanDirectiveHistory } from "./HumanDirectiveHistory";
import { IssueLedgerView } from "./IssueLedger";
import { ResearchBacklogView } from "./ResearchBacklog";

/** 現在の選択肢を、最終確認前から構造化stateとして参照可能にする */
function DecisionSnapshot({ discussion }: { discussion: DiscussionView }) {
  const state = discussion.state;
  if (!state?.options?.length) return null;
  return (
    <details className="decision-snapshot state-disclosure">
      <summary>Current options ({state.options.length})</summary>
      <OptionGrid
        options={state.options}
        recommendedId={state.synthesis?.recommendation_id}
      />
    </details>
  );
}

/** 現時点の推奨と未解決数を、詳細を開く前に把握できる要約として表示する */
function DecisionPulse({ discussion }: { discussion: DiscussionView }) {
  const state = discussion.state;
  const synthesis = state?.synthesis;
  const issues = state?.issue_ledger || [];
  if (!synthesis?.recommendation) return null;
  return (
    <section className="decision-pulse">
      <span className="eyebrow">Current recommendation</span>
      <h3>{synthesis.recommendation}</h3>
      {synthesis.rationale && <p>{synthesis.rationale}</p>}
      <div className="decision-pulse-facts">
        <span>Options {state?.options?.length || 0}</span>
        <span>
          Open {issues.filter((item) => item.status === "open").length}
        </span>
        <span>Evidence {state?.evidence?.length || 0}</span>
      </div>
    </section>
  );
}

/** Brief、論点、調査、選択肢を優先度順に段階開示する */
export function DecisionStatePanel({
  discussion,
  config,
}: {
  discussion: DiscussionView;
  config: RuntimeConfig;
}) {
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
          <h2>Decision status</h2>
        </div>
        <span>Open {openCount}</span>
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
                Issues and audit
              </span>
              <small>Open {openCount}</small>
            </summary>
            <IssueLedgerView issues={issues} audit={state?.issue_audit} />
          </details>
        )}
        {!!(state?.research_backlog?.length || state?.evidence?.length) && (
          <details className="state-disclosure">
            <summary>
              <span>
                <FileSearch size={16} />
                Research and evidence
              </span>
              <small>Evidence {state?.evidence?.length || 0}</small>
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
            Confirm the brief to see issues and options here.
          </div>
        )}
      </div>
    </section>
  );
}
