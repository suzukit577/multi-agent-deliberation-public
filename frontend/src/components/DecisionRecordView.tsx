import { CheckCircle2, Download, ExternalLink, FileJson2 } from "lucide-react";

import type { DecisionRecord, Evidence } from "../domain/deliberation";

function TextList({ title, items }: { title: string; items?: string[] }) {
  /** 空項目はsectionごと省き、Decision Recordの要点密度を保つ */
  if (!items?.length) return null;
  return (
    <section className="record-section">
      <h3>{title}</h3>
      <ul>
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </section>
  );
}

export function DecisionRecordView({
  report,
  evidence,
  discussionId,
  artifactsEnabled = true,
}: {
  report: DecisionRecord;
  evidence: Evidence[];
  discussionId: string;
  artifactsEnabled?: boolean;
}) {
  /** 推奨・比較理由・異論・実行項目を、監査可能な最終成果物として表示する */
  const evidenceById = new Map(evidence.map((item) => [item.id, item]));
  const supporting = (report.supporting_evidence_ids || [])
    .map((id) => evidenceById.get(id))
    .filter((item): item is Evidence => Boolean(item));
  return (
    <section className="final-report decision-record">
      <header className="report-header">
        <div>
          <span className="report-icon">
            <CheckCircle2 size={21} />
          </span>
          <div>
            <span className="eyebrow">意思決定記録</span>
            <h2>{report.title || "意思決定記録"}</h2>
          </div>
        </div>
        {import.meta.env.MODE !== "demo" && artifactsEnabled && (
          <div className="download-actions">
            <a
              className="icon-text-button"
              href={`/api/v1/discussions/${discussionId}/report`}
              title="Markdownをダウンロード"
            >
              <Download size={16} />
              Markdown
            </a>
            <a
              className="icon-text-button"
              href={`/api/v1/discussions/${discussionId}/trace`}
              title="実行トレースをダウンロード"
            >
              <FileJson2 size={16} />
              実行記録
            </a>
          </div>
        )}
      </header>
      <div className="conclusion-block">
        <span>推奨案</span>
        <p>{report.recommendation || "推奨案は生成されませんでした。"}</p>
        {report.executive_summary && <small>{report.executive_summary}</small>}
      </div>
      {report.rationale && (
        <section className="rationale-block">
          <h3>判断根拠</h3>
          <p>{report.rationale}</p>
        </section>
      )}
      {!!report.criteria_assessment?.length && (
        <section className="record-table-section">
          <h3>判断基準への適合</h3>
          <table className="record-table">
            <tbody>
              {report.criteria_assessment.map((item) => (
                <tr key={item.criterion}>
                  <th>{item.criterion}</th>
                  <td>{item.assessment}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
      <div className="record-grid">
        <TextList title="異論・少数意見" items={report.dissenting_views} />
        <TextList title="前提・リスク" items={report.assumptions_and_risks} />
        <TextList title="残課題" items={report.remaining_questions} />
        <TextList title="実行時の注意" items={report.warnings} />
        <TextList
          title="未取得の専門レビュー"
          items={report.missing_review_perspective_ids}
        />
        <TextList
          title="未完了の調査要求"
          items={report.unresolved_research_request_ids}
        />
        {!!supporting.length && (
          <section className="record-section">
            <h3>参照した根拠</h3>
            <ul className="record-evidence">
              {supporting.map((item) => (
                <li key={item.id}>
                  <a href={item.url} target="_blank" rel="noopener noreferrer">
                    {item.id}: {item.title} <ExternalLink size={12} />
                  </a>
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>
      {!!report.options_considered?.length && (
        <section className="record-table-section">
          <h3>選択肢の扱い</h3>
          <table className="record-table">
            <tbody>
              {report.options_considered.map((item) => (
                <tr key={item.option_id}>
                  <th>{item.option_id}</th>
                  <td>
                    <strong>{item.disposition}</strong> {item.reason}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
      {!!report.action_items?.length && (
        <section className="record-table-section action-table">
          <h3>次に行うこと</h3>
          <table className="record-table">
            <thead>
              <tr>
                <th>実施内容</th>
                <th>担当</th>
                <th>時期</th>
              </tr>
            </thead>
            <tbody>
              {report.action_items.map((item) => (
                <tr key={`${item.action}-${item.owner}`}>
                  <td>{item.action}</td>
                  <td>{item.owner}</td>
                  <td>{item.timing}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </section>
  );
}
