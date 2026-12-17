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

/** session状態を、ユーザーが今すべき操作へ変換する */
function guidanceFor(discussion: DiscussionView): Guidance {
  const active = discussion.active_role
    ? roleLabels[discussion.active_role]
    : "エージェント";
  const guidance: Record<SessionStatus, Guidance> = {
    starting: {
      title: "検討を準備しています",
      detail: "入力は不要です。最初の前提案を待っています。",
      label: "待機中",
      tone: "active",
      icon: LoaderCircle,
    },
    running: {
      title: `${active}が処理中です`,
      detail:
        "入力は不要です。生成中の応答と確定結果は議論領域へ反映されます。",
      label: "待機中",
      tone: "active",
      icon: CircleDotDashed,
    },
    waiting_brief: {
      title: "判断の前提を確認してください",
      detail: "判断基準と調査範囲を修正し、内容を確定してください。",
      label: "操作が必要",
      tone: "waiting",
      icon: Hand,
    },
    waiting_decision: {
      title: "推奨案の判断が必要です",
      detail: "承認して記録するか、追加検討の指示を入力してください。",
      label: "操作が必要",
      tone: "waiting",
      icon: Hand,
    },
    stopping: {
      title: "停止処理を待っています",
      detail: "実行中の処理が終わり次第、安全に停止します。",
      label: "停止中",
      tone: "active",
      icon: LoaderCircle,
    },
    stopped: {
      title: "検討を停止しました",
      detail: "必要であれば新しい検討を開始してください。",
      label: "停止済み",
      tone: "complete",
      icon: Square,
    },
    complete: {
      title: "意思決定記録を作成しました",
      detail: "推奨、異論、残課題と次のアクションを確認できます。",
      label: "完了",
      tone: "complete",
      icon: CheckCircle2,
    },
    failed: {
      title: "実行を完了できませんでした",
      detail: "エラー内容を確認し、必要であれば新しい検討を開始してください。",
      label: "要確認",
      tone: "failed",
      icon: AlertTriangle,
    },
  };
  return guidance[discussion.status];
}

/** 現在状態、Human Checkpoint、メトリクスを判断用の操作領域へ集約する */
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
  const state = discussion.state;
  const guidance = guidanceFor(discussion);
  const Icon = guidance.icon;
  return (
    <aside className="workspace-control" aria-label="現在の操作">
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
            <span className="guidance-label">{guidance.label}</span>
          </header>
          <h2>{guidance.title}</h2>
          <p>{guidance.detail}</p>
        </section>
        {!!discussion.metrics_summary.structured_failures && (
          <section className="run-quality-warning" role="status">
            <AlertTriangle size={17} />
            <div>
              <strong>代替結果を含みます</strong>
              <p>
                {discussion.metrics_summary.incomplete_outputs
                  ? `生成上限に達した応答が${discussion.metrics_summary.incomplete_outputs}件あります。承認前に該当ログを確認してください。`
                  : "解釈できなかった構造化出力があります。承認前に該当ログを確認してください。"}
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
