import { useText } from "../language";
import { AlertTriangle, Gauge, ListChecks } from "lucide-react";

import type { MetricsSummary } from "../domain/runtime";
import { formatDuration, metricFacts, roleLabels } from "../utils";

export function MetricsView({ metrics }: { metrics: MetricsSummary }) {
  const t = useText();
  /** Reserve space for a collapsible breakdown of usage and latency by role. */
  return (
    <details className="metrics-panel">
      <summary>
        <Gauge size={17} />
        <span>{t("Run metrics")}</span>
        <span>
          {formatDuration(metrics.llm_ms)} /{" "}
          {metrics.eval_tokens?.toLocaleString()} {t("tokens")}
        </span>
      </summary>
      <div className="metric-facts">
        {metricFacts(metrics).map((fact) => (
          <div key={fact.label}>
            <span>{t(fact.label)}</span>
            <strong>{fact.value}</strong>
          </div>
        ))}
      </div>
      {!!metrics.by_role?.length && (
        <div className="metrics-table-wrap">
          <table className="metrics-table">
            <thead>
              <tr>
                <th>{t("Owner")}</th>
                <th>{t("Calls")}</th>
                <th>{t("Input")}</th>
                <th>{t("Output")}</th>
                <th>{t("Elapsed time")}</th>
              </tr>
            </thead>
            <tbody>
              {metrics.by_role.map((row) => (
                <tr key={row.role}>
                  <td>{t(roleLabels[row.role])}</td>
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
          {t("Structured output fallbacks:")} {metrics.structured_failures}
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
  const t = useText();
  /** Distinguish an interruption without a decision record from a completed discussion. */
  return (
    <div className={`terminal-notice ${failed ? "failed" : ""}`}>
      {failed ? <AlertTriangle size={19} /> : <ListChecks size={19} />}
      <div>
        <strong>{failed ? t("Run failed") : t("Discussion stopped")}</strong>
        <p>
          {message ||
            (failed
              ? t("Check the server log.")
              : t("No decision record was generated."))}
        </p>
      </div>
    </div>
  );
}
