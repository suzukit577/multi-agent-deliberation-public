import { AlertTriangle, Gauge, ListChecks } from "lucide-react";

import type { MetricsSummary } from "../domain/runtime";
import { formatDuration, metricFacts, roleLabels } from "../utils";

export function MetricsView({ metrics }: { metrics: MetricsSummary }) {
  /** 実行前から同じ位置を確保し、agent別の費用・遅延を折りたたんで表示する */
  return (
    <details className="metrics-panel">
      <summary>
        <Gauge size={17} />
        <span>Run metrics</span>
        <span>
          {formatDuration(metrics.llm_ms)} /{" "}
          {metrics.eval_tokens?.toLocaleString()} tokens
        </span>
      </summary>
      <div className="metric-facts">
        {metricFacts(metrics).map((fact) => (
          <div key={fact.label}>
            <span>{fact.label}</span>
            <strong>{fact.value}</strong>
          </div>
        ))}
      </div>
      {!!metrics.by_role?.length && (
        <div className="metrics-table-wrap">
          <table className="metrics-table">
            <thead>
              <tr>
                <th>Owner</th>
                <th>Calls</th>
                <th>Input</th>
                <th>Output</th>
                <th>Elapsed time</th>
              </tr>
            </thead>
            <tbody>
              {metrics.by_role.map((row) => (
                <tr key={row.role}>
                  <td>{roleLabels[row.role]}</td>
                  <td>{row.calls}</td>
                  <td>{row.prompt_tokens.toLocaleString()}</td>
                  <td>{row.eval_tokens.toLocaleString()}</td>
                  <td>{formatDuration(row.llm_ms)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {!!metrics.structured_failures && (
        <p className="metric-warning">
          <AlertTriangle size={16} />
          Structured output fallbacks: {metrics.structured_failures}
          {!!metrics.incomplete_outputs &&
            ` (output limit reached: ${metrics.incomplete_outputs})`}
        </p>
      )}
    </details>
  );
}

export function StoppedNotice({
  failed,
  message,
}: {
  failed: boolean;
  message?: string;
}) {
  /** Decision Recordがない終了を正常完了と区別し、次の操作を誤認させない */
  return (
    <div className={`terminal-notice ${failed ? "failed" : ""}`}>
      {failed ? <AlertTriangle size={19} /> : <ListChecks size={19} />}
      <div>
        <strong>{failed ? "Run failed" : "Discussion stopped"}</strong>
        <p>
          {message ||
            (failed
              ? "Check the server log."
              : "No decision record was generated.")}
        </p>
      </div>
    </div>
  );
}
