import { ArrowRight, CornerDownRight, MessageSquareReply } from "lucide-react";
import type { MouseEvent } from "react";

import type { DeliberationTurn, FeedbackItem } from "../domain/deliberation";
import { roleLabels } from "../utils";

const kindLabels: Record<DeliberationTurn["kind"], string> = {
  evidence: "Evidence",
  proposal: "Proposal",
  review: "Expert reviews",
  challenge: "Challenge",
  response: "Response and revision",
  synthesis: "Synthesis",
  human: "Additional instructions",
};

/** 内部role IDを宛先として読める短い表示名へ変換する */
function recipientLabel(value: string): string {
  if (value === "human") return "You";
  return roleLabels[value] || value;
}

/** 閉じたdetails内の参照先も開いてから表示位置へ移動する */
function revealTarget(event: MouseEvent<HTMLAnchorElement>, targetId: string) {
  const target = document.getElementById(targetId);
  if (!target) return;
  event.preventDefault();
  let parent = target.parentElement;
  while (parent) {
    if (parent instanceof HTMLDetailsElement) parent.open = true;
    parent = parent.parentElement;
  }
  target.scrollIntoView({ behavior: "smooth", block: "center" });
}

/** state上の参照IDを、実際の表示要素へ遷移できるbadgeとして描画する */
function ReferenceLink({ id, targetId }: { id: string; targetId: string }) {
  return (
    <a
      className="conversation-reference"
      href={`#${targetId}`}
      onClick={(event) => revealTarget(event, targetId)}
    >
      {id}
    </a>
  );
}

/** 発言IDと返信先を使い、構造化stateからagent間の議論threadを描画する */
export function DeliberationThread({
  turns,
  feedbackItems,
}: {
  turns: DeliberationTurn[];
  feedbackItems: FeedbackItem[];
}) {
  if (!turns.length) return null;
  const turnsById = new Map(turns.map((turn) => [turn.id, turn]));
  const feedbackById = new Map(feedbackItems.map((item) => [item.id, item]));
  const cycles = new Map<number, DeliberationTurn[]>();
  for (const turn of turns) {
    cycles.set(turn.cycle, [...(cycles.get(turn.cycle) || []), turn]);
  }

  return (
    <section className="deliberation-thread" aria-label="Agent discussion">
      {[...cycles.entries()].map(([cycle, items]) => (
        <section className="conversation-cycle" key={cycle}>
          <header className="conversation-cycle-header">
            <MessageSquareReply size={15} />
            <span>Discussion {cycle}</span>
          </header>
          {items.map((turn) => {
            const parentIds = turn.reply_to_ids || [];
            const parents = parentIds
              .map((id) => turnsById.get(id))
              .filter((item): item is DeliberationTurn => Boolean(item));
            return (
              <article
                id={`turn-${turn.id}`}
                className={`conversation-turn conversation-turn-${turn.speaker}`}
                key={turn.id}
              >
                <header>
                  <strong>{turn.speaker_label}</strong>
                  <span>{kindLabels[turn.kind]}</span>
                  <small>{turn.id}</small>
                </header>
                {!!parents.length && (
                  <div className="conversation-reply">
                    <CornerDownRight size={13} />
                    In reply to{" "}
                    {parents.map((parent, index) => (
                      <span key={parent.id}>
                        {index > 0 && " / "}
                        <a href={`#turn-${parent.id}`}>
                          {parent.id} {parent.speaker_label}
                        </a>
                      </span>
                    ))}
                  </div>
                )}
                <p>{turn.content}</p>
                <footer>
                  {!!turn.recipients.length && (
                    <span className="conversation-recipients">
                      <ArrowRight size={12} />
                      {turn.recipients.map(recipientLabel).join(", ")}
                    </span>
                  )}
                  {turn.research_request_ids?.map((id) => (
                    <ReferenceLink
                      id={id}
                      key={`${turn.id}-${id}`}
                      targetId={`research-${id}`}
                    />
                  ))}
                  {turn.feedback_ids?.map((id) => (
                    <ReferenceLink
                      id={id}
                      key={`${turn.id}-${id}`}
                      targetId={`turn-${feedbackById.get(id)?.source_turn_id || turn.id}`}
                    />
                  ))}
                  {turn.issue_ids.map((id) => (
                    <ReferenceLink
                      id={id}
                      key={`${turn.id}-${id}`}
                      targetId={`issue-${id}`}
                    />
                  ))}
                  {turn.evidence_ids.map((id) => (
                    <ReferenceLink
                      id={id}
                      key={`${turn.id}-${id}`}
                      targetId={`evidence-${id}`}
                    />
                  ))}
                </footer>
              </article>
            );
          })}
        </section>
      ))}
    </section>
  );
}
