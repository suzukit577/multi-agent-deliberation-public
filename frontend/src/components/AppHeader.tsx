import { CircleStop, Network, Plus, RotateCcw } from "lucide-react";

import type { SessionStatus } from "../domain/runtime";
import { terminalStatuses } from "../utils";

const statusLabels: Record<SessionStatus, string> = {
  starting: "開始中",
  running: "実行中",
  waiting_brief: "前提の確認待ち",
  waiting_decision: "最終判断待ち",
  stopping: "停止処理中",
  stopped: "停止済み",
  complete: "完了",
  failed: "失敗",
};

/** アプリ名、実行状態、session操作を全画面で一貫して表示する */
export function AppHeader({
  status,
  badge,
  busy = false,
  canStop = false,
  onStop,
  onReset,
}: {
  status?: SessionStatus;
  badge?: string;
  busy?: boolean;
  canStop?: boolean;
  onStop?: () => void;
  onReset?: () => void;
}) {
  return (
    <header className="app-header">
      <div className="brand">
        <span className="brand-mark">
          <Network size={20} />
        </span>
        <span>
          <strong>Multi-Agent Deliberation</strong>
          <small>根拠と異論を整理する意思決定支援</small>
        </span>
      </div>
      <div className="header-actions">
        {(status || badge) && (
          <span
            className={`status-indicator ${status ? `status-${status}` : ""}`}
          >
            {badge || (status ? statusLabels[status] : "")}
          </span>
        )}
        {canStop && onStop && (
          <button
            className="icon-text-button danger-button"
            onClick={onStop}
            disabled={busy}
            title="現在のagent完了後に停止"
          >
            <CircleStop size={16} />
            停止
          </button>
        )}
        {status && onReset && (
          <button
            className="icon-text-button"
            onClick={onReset}
            title="現在の議論を閉じて新規作成"
          >
            {terminalStatuses.has(status) ? (
              <Plus size={16} />
            ) : (
              <RotateCcw size={16} />
            )}
            新しい検討
          </button>
        )}
      </div>
    </header>
  );
}
