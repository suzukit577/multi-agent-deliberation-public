import { useText } from "../language";
import { CheckCircle2, RefreshCw, Send } from "lucide-react";
import { FormEvent, useState } from "react";

import type { DecisionCheckpoint as Checkpoint } from "../domain/runtime";

export function DecisionCheckpoint({
  checkpoint,
  maxLength,
  busy,
  onSubmit,
}: {
  checkpoint: Checkpoint;
  maxLength: number;
  busy: boolean;
  onSubmit: (
    action: "accept" | "continue",
    feedback: string,
    targetIssueIds: string[],
  ) => Promise<void>;
}) {
  const t = useText();
  /** Let the user approve the recommendation or request another round within budget. */
  const [action, setAction] = useState<"accept" | "continue">("accept");
  const [feedback, setFeedback] = useState("");
  const [targetIssueIds, setTargetIssueIds] = useState<string[]>([]);

  /** Validate the input and send issue IDs only for a request to continue. */
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (action === "continue" && !feedback.trim()) return;
    await onSubmit(
      action,
      feedback.trim(),
      action === "continue" ? targetIssueIds : [],
    );
  }

  /** Update the selection without duplicating issue IDs. */
  function toggleIssue(issueId: string) {
    setTargetIssueIds((current) =>
      current.includes(issueId)
        ? current.filter((item) => item !== issueId)
        : [...current, issueId],
    );
  }

  return (
    <form className="intervention-panel decision-checkpoint" onSubmit={submit}>
      <header className="intervention-header">
        <span className="intervention-icon">
          <CheckCircle2 size={19} />
        </span>
        <div>
          <span className="eyebrow">{t("Review 2 of 2")}</span>
          <h2>{t("Review the recommendation")}</h2>
        </div>
      </header>
      <div className="checkpoint-summary">
        <span>{t("Proposed recommendation")}</span>
        <h3>
          {checkpoint.synthesis.recommendation ||
            t("Review the proposed decision")}
        </h3>
        {checkpoint.synthesis.rationale && (
          <p>{checkpoint.synthesis.rationale}</p>
        )}
      </div>
      {!!checkpoint.synthesis.tradeoffs?.length && (
        <div className="issue-strip">
          {checkpoint.synthesis.tradeoffs.map((item) => (
            <span key={item}>{item}</span>
          ))}
        </div>
      )}
      <div
        className="decision-actions"
        role="group"
        aria-label={t("Next step")}
      >
        <button
          aria-pressed={action === "accept"}
          className={action === "accept" ? "selected" : ""}
          type="button"
          onClick={() => setAction("accept")}
        >
          <CheckCircle2 size={18} />
          <span>
            <strong>{t("Approve and record")}</strong>
            <small>{t("Create a decision record")}</small>
          </span>
        </button>
        <button
          aria-pressed={action === "continue"}
          className={action === "continue" ? "selected" : ""}
          type="button"
          disabled={!checkpoint.can_continue}
          onClick={() => setAction("continue")}
        >
          <RefreshCw size={18} />
          <span>
            <strong>{t("Request another round")}</strong>
            <small>
              {t("Rounds left:")} {checkpoint.remaining_continuations}
            </small>
          </span>
        </button>
      </div>
      {action === "continue" && !!checkpoint.issues?.length && (
        <fieldset className="checkpoint-issue-picker">
          <legend>{t("Issues to revisit (optional)")}</legend>
          {checkpoint.issues.map((issue) => (
            <label key={issue.id}>
              <input
                type="checkbox"
                checked={targetIssueIds.includes(issue.id)}
                onChange={() => toggleIssue(issue.id)}
              />
              <span>
                <strong>{issue.id}</strong>
                {issue.issue}
              </span>
            </label>
          ))}
        </fieldset>
      )}
      <textarea
        className="correction-input"
        aria-label={
          action === "continue"
            ? t("Instructions for the next round")
            : t("Note for the record")
        }
        value={feedback}
        onChange={(event) => setFeedback(event.target.value)}
        maxLength={maxLength}
        placeholder={
          action === "continue"
            ? t("What needs more research, greater weight or correction?")
            : t("Add a note to the record (optional)")
        }
        rows={4}
      />
      <footer className="intervention-actions">
        <span>
          {action === "continue"
            ? t("The next round will use your additional instructions.")
            : t("The record will include the recommendation and objections.")}
        </span>
        <button
          className="primary-button"
          disabled={busy || (action === "continue" && !feedback.trim())}
          type="submit"
        >
          <Send size={17} />
          {busy
            ? t("Sending…")
            : action === "continue"
              ? t("Start another round")
              : t("Create record")}
        </button>
      </footer>
    </form>
  );
}
