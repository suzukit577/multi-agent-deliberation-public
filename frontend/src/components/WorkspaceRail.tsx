import { useText } from "../language";
import {
  AlertTriangle,
  CheckCircle2,
  CircleDotDashed,
  Hand,
  LoaderCircle,
  Square,
} from "lucide-react";
import type { ComponentType } from "react";

import type {
  DecisionCheckpoint as Checkpoint,
  DiscussionView,
  RuntimeConfig,
  SessionStatus,
} from "../domain/runtime";
import { roleLabels } from "../utils";
import { BriefEditor } from "./BriefEditor";
import { DecisionCheckpoint } from "./DecisionCheckpoint";
import { MetricsView, StoppedNotice } from "./RunSummary";

interface Guidance {
  title: string;
  detail: string;
  label: string;
  tone: "active" | "waiting" | "complete" | "failed";
  icon: ComponentType<{ size?: number; className?: string }>;
}

/** Map session status to the next action for the user. */
function guidanceFor(discussion: DiscussionView): Guidance {
  const active = discussion.active_role
    ? roleLabels[discussion.active_role]
    : "Agents";
  const guidance: Record<SessionStatus, Guidance> = {
    starting: {
      title: "Preparing the discussion",
      detail: "Wait for the initial brief. No action is needed yet.",
      label: "Waiting",
      tone: "active",
      icon: LoaderCircle,
    },
    running: {
      title: discussion.active_role
        ? `${active} is working`
        : "Agents are working",
      detail:
        "You can follow live responses and completed results in the discussion.",
      label: "Waiting",
      tone: "active",
      icon: CircleDotDashed,
    },
    waiting_brief: {
      title: "Review the decision brief",
      detail: "Edit the criteria and research scope, then confirm the brief.",
      label: "Action required",
      tone: "waiting",
      icon: Hand,
    },
    waiting_decision: {
      title: "Decide how to proceed",
      detail:
        "Approve the recommendation or provide instructions for another round.",
      label: "Action required",
      tone: "waiting",
      icon: Hand,
    },
    stopping: {
      title: "Waiting for the run to stop",
      detail: "The run will stop when the current operation finishes.",
      label: "Stopping",
      tone: "active",
      icon: LoaderCircle,
    },
    stopped: {
      title: "Discussion stopped",
      detail: "Start another discussion if needed.",
      label: "Stopped",
      tone: "complete",
      icon: Square,
    },
    complete: {
      title: "Decision record complete",
      detail:
        "Review the recommendation, objections, open questions and next steps.",
      label: "Complete",
      tone: "complete",
      icon: CheckCircle2,
    },
    failed: {
      title: "The run could not finish",
      detail: "Review the error and start a new discussion if needed.",
      label: "Review needed",
      tone: "failed",
      icon: AlertTriangle,
    },
  };
  return guidance[discussion.status];
}

/** Keep status, the human checkpoint and metrics together. */
export function WorkspaceRail({
  discussion,
  config,
  busy,
  onBrief,
  onDecision,
}: {
  discussion: DiscussionView;
  config: RuntimeConfig;
  busy: boolean;
  onBrief: Parameters<typeof BriefEditor>[0]["onSubmit"];
  onDecision: Parameters<typeof DecisionCheckpoint>[0]["onSubmit"];
}) {
  const t = useText();
  const state = discussion.state;
  const guidance = guidanceFor(discussion);
  const Icon = guidance.icon;
  return (
    <aside className="workspace-control" aria-label={t("Current action")}>
      <div className="workspace-rail-sticky">
        <section
          className={`guidance-panel guidance-${guidance.tone}`}
          aria-live="polite"
        >
          <header>
            <span className="guidance-icon">
              <Icon
                size={18}
                className={
                  ["starting", "stopping"].includes(discussion.status)
                    ? "spin"
                    : undefined
                }
              />
            </span>
            <span className="guidance-label">{t(guidance.label)}</span>
          </header>
          <h2>{t(guidance.title)}</h2>
          <p>{t(guidance.detail)}</p>
        </section>
        {!!discussion.metrics_summary.structured_failures && (
          <section className="run-quality-warning" role="status">
            <AlertTriangle size={17} />
            <div>
              <strong>{t("Includes fallback results")}</strong>
              <p>
                {discussion.metrics_summary.incomplete_outputs
                  ? `Responses that hit the output limit: ${discussion.metrics_summary.incomplete_outputs}. Review the affected logs before approval.`
                  : t(
                      "A structured response could not be parsed. Review its log before approval.",
                    )}
              </p>
            </div>
          </section>
        )}
        {discussion.status === "waiting_brief" && (
          <BriefEditor
            value={discussion.interrupt_value || state?.brief}
            config={config}
            reviewerCount={state?.reviewer_count || 2}
            busy={busy}
            onSubmit={onBrief}
          />
        )}
        {discussion.status === "waiting_decision" && (
          <DecisionCheckpoint
            checkpoint={discussion.interrupt_value as Checkpoint}
            maxLength={config.limits.feedback}
            busy={busy}
            onSubmit={onDecision}
          />
        )}
        {discussion.status === "stopped" && <StoppedNotice failed={false} />}
        {discussion.status === "failed" && (
          <StoppedNotice failed message={discussion.error} />
        )}
        <MetricsView metrics={discussion.metrics_summary} />
      </div>
    </aside>
  );
}
