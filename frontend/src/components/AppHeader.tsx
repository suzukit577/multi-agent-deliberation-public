import { CircleStop, Network, Plus, RotateCcw } from "lucide-react";

import type { SessionStatus } from "../domain/runtime";
import { terminalStatuses } from "../utils";

const statusLabels: Record<SessionStatus, string> = {
  starting: "Starting",
  running: "Running",
  waiting_brief: "Awaiting brief review",
  waiting_decision: "Awaiting final decision",
  stopping: "Stopping",
  stopped: "Stopped",
  complete: "Complete",
  failed: "Failed",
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
          <small>Review evidence and objections before deciding</small>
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
            title="Stop after the current agent finishes"
          >
            <CircleStop size={16} />
            Stop
          </button>
        )}
        {status && onReset && (
          <button
            className="icon-text-button"
            onClick={onReset}
            title="Close this discussion and start another"
          >
            {terminalStatuses.has(status) ? (
              <Plus size={16} />
            ) : (
              <RotateCcw size={16} />
            )}
            New discussion
          </button>
        )}
      </div>
    </header>
  );
}
