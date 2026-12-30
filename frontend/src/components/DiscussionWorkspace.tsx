import { useText } from "../language";
import { Layers3, Search, Settings2 } from "lucide-react";

import type { DiscussionView, RuntimeConfig } from "../domain/runtime";
import { terminalStatuses } from "../utils";
import { AgentActivityPanel } from "./AgentActivityPanel";
import { BriefEditor } from "./BriefEditor";
import { DecisionCheckpoint } from "./DecisionCheckpoint";
import { DecisionRecordView } from "./DecisionRecordView";
import { DecisionStatePanel } from "./DecisionStatePanel";
import { WorkflowBar } from "./WorkflowBar";
import { WorkspaceRail } from "./WorkspaceRail";

/** Separate progress, the current decision and the human checkpoint. */
export function DiscussionWorkspace({
  config,
  busy,
  connected,
  discussion,
  onBrief,
  onDecision,
  artifactsEnabled = true,
  connectionLabel,
}: {
  config: RuntimeConfig;
  busy: boolean;
  connected: boolean;
  discussion: DiscussionView;
  onBrief: Parameters<typeof BriefEditor>[0]["onSubmit"];
  onDecision: Parameters<typeof DecisionCheckpoint>[0]["onSubmit"];
  artifactsEnabled?: boolean;
  connectionLabel?: string;
}) {
  const t = useText();
  const state = discussion.state;
  const profile = state?.run_profile
    ? config.profiles[state.run_profile]
    : undefined;
  const hasOutcome = discussion.status === "complete" && state?.final_report;

  return (
    <main className="discussion-page">
      <section className="run-context">
        <div className="theme-summary">
          <span className="eyebrow">{t("Current question")}</span>
          <h1>{state?.question || t("Preparing")}</h1>
        </div>
        <div className="run-facts">
          <span>
            <Settings2 size={14} />
            OpenAI / {state?.model || "-"}
          </span>
          <span>
            <Layers3 size={14} />
            {profile ? t(profile.label) : "-"}
          </span>
          <span>
            <Search size={14} />
            {t("Web search")} {state?.web_search_enabled ? t("On") : t("Off")}
          </span>
          <span
            className={connected && !connectionLabel ? "connection-live" : ""}
          >
            <span className="connection-dot" />
            {connectionLabel ||
              (connected
                ? t("Connected")
                : terminalStatuses.has(discussion.status)
                  ? t("Ended")
                  : t("Connecting"))}
          </span>
        </div>
      </section>
      <WorkflowBar discussion={discussion} />
      <div
        className={`discussion-workspace ${hasOutcome ? "has-outcome" : ""}`}
      >
        {hasOutcome && (
          <section className="workspace-outcome">
            <DecisionRecordView
              report={state.final_report!}
              evidence={state.evidence || []}
              discussionId={discussion.id}
              artifactsEnabled={artifactsEnabled}
            />
          </section>
        )}
        <AgentActivityPanel discussion={discussion} />
        <div className="workspace-sidebar">
          <WorkspaceRail
            discussion={discussion}
            config={config}
            busy={busy}
            onBrief={onBrief}
            onDecision={onDecision}
          />
          <DecisionStatePanel discussion={discussion} config={config} />
        </div>
      </div>
    </main>
  );
}
