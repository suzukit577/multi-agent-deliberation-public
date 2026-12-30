import { useText } from "../language";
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
  const t = useText();
  /** Keep the approved brief available as a collapsible reference for later steps. */
  const lists = [
    ["Decision criteria", brief.decision_criteria],
    ["Constraints and exclusions", brief.constraints],
    ["Research questions", brief.research_questions],
  ] as const;
  return (
    <details className="framework-summary">
      <summary>
        <Target size={17} />
        <span>{t("Decision brief")}</span>
        <span>{brief.decision_statement}</span>
      </summary>
      <div className="framework-core">
        <div>
          <span>{t("Decision")}</span>
          <p>{brief.decision_statement}</p>
        </div>
        <div>
          <span>{t("Scope")}</span>
          <p>{brief.scope}</p>
        </div>
        <div>
          <span>{t("Deliverable")}</span>
          <p>{brief.desired_output}</p>
        </div>
        <div>
          <span>{t("Success criteria")}</span>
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
        <span>{t("Expert reviews")}</span>
        {brief.selected_perspectives.map((id) => (
          <strong key={id}>{config.perspectives[id]?.label || id}</strong>
        ))}
      </div>
    </details>
  );
}
