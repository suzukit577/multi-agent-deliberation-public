import { Target } from "lucide-react";

import type { DecisionBrief } from "../domain/deliberation";
import type { RuntimeConfig } from "../domain/runtime";

export function BriefSummary({
  brief,
  config,
}: {
  brief: DecisionBrief;
  config: RuntimeConfig;
}) {
  /** 承認済みBriefを折りたたみ表示し、後続agentの判断境界を参照可能にする */
  const lists = [
    ["判断基準", brief.decision_criteria],
    ["制約・対象外", brief.constraints],
    ["調査質問", brief.research_questions],
  ] as const;
  return (
    <details className="framework-summary">
      <summary>
        <Target size={17} />
        <span>判断の前提</span>
        <span>{brief.decision_statement}</span>
      </summary>
      <div className="framework-core">
        <div>
          <span>意思決定</span>
          <p>{brief.decision_statement}</p>
        </div>
        <div>
          <span>範囲</span>
          <p>{brief.scope}</p>
        </div>
        <div>
          <span>成果物</span>
          <p>{brief.desired_output}</p>
        </div>
        <div>
          <span>成功状態</span>
          <p>{brief.success_state}</p>
        </div>
      </div>
      <div className="framework-lists">
        {lists.map(([label, items]) => (
          <div key={label}>
            <span>{label}</span>
            <ul>
              {items.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="brief-perspectives">
        <span>専門レビュー</span>
        {brief.selected_perspectives.map((id) => (
          <strong key={id}>{config.perspectives[id]?.label || id}</strong>
        ))}
      </div>
    </details>
  );
}
