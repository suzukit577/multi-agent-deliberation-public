import { useText } from "../language";
import { ArrowRight, Check, ClipboardCheck } from "lucide-react";
import { FormEvent, useState } from "react";

import type { DecisionBrief } from "../domain/deliberation";
import type { RuntimeConfig } from "../domain/runtime";

const emptyBrief: DecisionBrief = {
  decision_statement: "",
  scope: "",
  desired_output: "",
  success_state: "",
  decision_criteria: [],
  constraints: [],
  research_questions: [],
  selected_perspectives: [],
};

function lines(value: string): string[] {
  /** Convert edited lines to an API array without blank entries. */
  return value
    .split("\n")
    .map((item) => item.trim())
    .filter(Boolean);
}

export function BriefEditor({
  value,
  config,
  reviewerCount,
  busy,
  onSubmit,
}: {
  value: unknown;
  config: RuntimeConfig;
  reviewerCount: number;
  busy: boolean;
  onSubmit: (brief: DecisionBrief) => Promise<void>;
}) {
  const t = useText();
  /** Let the user edit research questions and review perspectives before approving the brief. */
  const payload =
    typeof value === "object" && value
      ? (value as Record<string, unknown>)
      : {};
  const source =
    typeof payload.brief === "object" && payload.brief
      ? payload.brief
      : payload;
  const initial = { ...emptyBrief, ...source } as DecisionBrief;
  const [brief, setBrief] = useState(initial);
  const [criteria, setCriteria] = useState(
    initial.decision_criteria.join("\n"),
  );
  const [constraints, setConstraints] = useState(
    initial.constraints.join("\n"),
  );
  const [questions, setQuestions] = useState(
    initial.research_questions.join("\n"),
  );

  function togglePerspective(id: string) {
    /** Respect the review budget and preserve the order proposed by the facilitator. */
    setBrief((current) => {
      const selected = current.selected_perspectives.includes(id)
        ? current.selected_perspectives.filter((item) => item !== id)
        : [...current.selected_perspectives, id].slice(-reviewerCount);
      return { ...current, selected_perspectives: selected };
    });
  }

  async function submit(event: FormEvent) {
    /** Convert the fields back into one DecisionBrief before submission. */
    event.preventDefault();
    await onSubmit({
      ...brief,
      decision_criteria: lines(criteria),
      constraints: lines(constraints),
      research_questions: lines(questions),
    });
  }

  return (
    <form className="intervention-panel brief-editor" onSubmit={submit}>
      <header className="intervention-header">
        <span className="intervention-icon">
          <ClipboardCheck size={19} />
        </span>
        <div>
          <span className="eyebrow">{t("Review 1 of 2")}</span>
          <h2>{t("Review the brief")}</h2>
        </div>
      </header>
      <div className="brief-grid">
        {(
          [
            ["decision_statement", "Decision"],
            ["scope", "Scope"],
            ["desired_output", "Deliverable"],
            ["success_state", "Success criteria"],
          ] as const
        ).map(([key, label]) => (
          <label className="field" key={key}>
            <span>{t(label)}</span>
            <textarea
              value={brief[key]}
              onChange={(event) =>
                setBrief((current) => ({
                  ...current,
                  [key]: event.target.value,
                }))
              }
              rows={3}
              required
            />
          </label>
        ))}
      </div>
      <div className="brief-grid brief-lists">
        <label className="field">
          <span>{t("Decision criteria")}</span>
          <textarea
            value={criteria}
            onChange={(event) => setCriteria(event.target.value)}
            rows={5}
          />
        </label>
        <label className="field">
          <span>{t("Constraints and exclusions")}</span>
          <textarea
            value={constraints}
            onChange={(event) => setConstraints(event.target.value)}
            rows={5}
          />
        </label>
        <label className="field">
          <span>{t("Research questions")}</span>
          <textarea
            value={questions}
            onChange={(event) => setQuestions(event.target.value)}
            rows={5}
          />
        </label>
      </div>
      <fieldset className="perspective-picker">
        <legend>
          {t("Expert reviews (up to")} {reviewerCount} {t("perspectives)")}
        </legend>
        <div>
          {Object.entries(config.perspectives).map(([id, item]) => (
            <label
              className={
                brief.selected_perspectives.includes(id) ? "selected" : ""
              }
              key={id}
            >
              <input
                type="checkbox"
                checked={brief.selected_perspectives.includes(id)}
                onChange={() => togglePerspective(id)}
              />
              <span>
                <strong>{t(item.label)}</strong>
                <small>{t(item.mandate)}</small>
              </span>
            </label>
          ))}
        </div>
      </fieldset>
      <footer className="intervention-actions">
        <span>
          {t("Confirm the brief to begin researching public sources.")}
        </span>
        <button
          className="primary-button"
          disabled={busy || !brief.selected_perspectives.length}
          type="submit"
        >
          <Check size={17} />
          {busy ? t("Saving…") : t("Confirm and continue")}
          <ArrowRight size={17} />
        </button>
      </footer>
    </form>
  );
}
