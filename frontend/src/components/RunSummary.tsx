import { AlertTriangle, Gauge, ListChecks } from "lucide-react";

import type { MetricsSummary } from "../domain/runtime";
import { formatDuration, metricFacts, roleLabels } from "../utils";

export function MetricsView({ metrics }: { metrics: MetricsSummary }) {
  /** 実行前から同じ位置を確保し、agent別の費用・遅延を折りたたんで表示する */
  return (
    <details className="metrics-panel">
      <summary>
        <Gauge size={17} />
        <span>実行メトリクス</span>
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
                <th>担当</th>
                <th>回数</th>
                <th>入力</th>
                <th>出力</th>
                <th>処理時間</th>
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
          構造化出力の代替結果: {metrics.structured_failures}回
          {!!metrics.incomplete_outputs &&
            `（生成上限到達 ${metrics.incomplete_outputs}回）`}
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
        <strong>{failed ? "実行に失敗しました" : "検討を停止しました"}</strong>
        <p>
          {message ||
            (failed
              ? "サーバーログを確認してください。"
              : "意思決定記録は生成されていません。")}
        </p>
      </div>
    </div>
  );
}
