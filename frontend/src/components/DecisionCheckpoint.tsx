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
  /** 推奨案を人が承認するか、budget内で追加検討へ戻すかを明示的に選ばせる */
  const [action, setAction] = useState<"accept" | "continue">("accept");
  const [feedback, setFeedback] = useState("");
  const [targetIssueIds, setTargetIssueIds] = useState<string[]>([]);

  /** 入力を検証し、追加検討時だけ対象論点IDを送信する */
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (action === "continue" && !feedback.trim()) return;
    await onSubmit(
      action,
      feedback.trim(),
      action === "continue" ? targetIssueIds : [],
    );
  }

  /** 同じ論点を重複させず、checkbox操作を選択IDへ反映する */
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
          <span className="eyebrow">Review 2 of 2</span>
          <h2>Review the recommendation</h2>
        </div>
      </header>
      <div className="checkpoint-summary">
        <span>Proposed recommendation</span>
        <h3>
          {checkpoint.synthesis.recommendation ||
            "Review the proposed decision"}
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
      <div className="decision-actions" role="group" aria-label="Next step">
        <button
          aria-pressed={action === "accept"}
          className={action === "accept" ? "selected" : ""}
          type="button"
          onClick={() => setAction("accept")}
        >
          <CheckCircle2 size={18} />
          <span>
            <strong>Approve and record</strong>
            <small>Create a decision record</small>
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
            <strong>Request another round</strong>
            <small>Rounds left: {checkpoint.remaining_continuations}</small>
          </span>
        </button>
      </div>
      {action === "continue" && !!checkpoint.issues?.length && (
        <fieldset className="checkpoint-issue-picker">
          <legend>Issues to revisit (optional)</legend>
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
            ? "Instructions for the next round"
            : "Note for the record"
        }
        value={feedback}
        onChange={(event) => setFeedback(event.target.value)}
        maxLength={maxLength}
        placeholder={
          action === "continue"
            ? "What needs more research, greater weight or correction?"
            : "Add a note to the record (optional)"
        }
        rows={4}
      />
      <footer className="intervention-actions">
        <span>
          {action === "continue"
            ? "The next round will use your additional instructions."
            : "The record will include the recommendation and objections."}
        </span>
        <button
          className="primary-button"
          disabled={busy || (action === "continue" && !feedback.trim())}
          type="submit"
        >
          <Send size={17} />
          {busy
            ? "Sending…"
            : action === "continue"
              ? "Start another round"
              : "Create record"}
        </button>
      </footer>
    </form>
  );
}
