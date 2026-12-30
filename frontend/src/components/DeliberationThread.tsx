import { useText } from "../language";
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

/** Use a short recipient label for each internal role ID. */
function recipientLabel(value: string): string {
  if (value === "human") return "You";
  return roleLabels[value] || value;
}

/** Expand collapsed sections before scrolling to the reference. */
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

/** Link a reference ID to its matching element in the discussion. */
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

/** Build the thread from turn IDs and reply targets. */
export function DeliberationThread({
  turns,
  feedbackItems,
}: {
  turns: DeliberationTurn[];
  feedbackItems: FeedbackItem[];
}) {
  const t = useText();
  if (!turns.length) return null;
  const turnsById = new Map(turns.map((turn) => [turn.id, turn]));
  const feedbackById = new Map(feedbackItems.map((item) => [item.id, item]));
  const cycles = new Map<number, DeliberationTurn[]>();
  for (const turn of turns) {
    cycles.set(turn.cycle, [...(cycles.get(turn.cycle) || []), turn]);
  }

  return (
    <section className="deliberation-thread" aria-label={t("Agent discussion")}>
      {[...cycles.entries()].map(([cycle, items]) => (
        <section className="conversation-cycle" key={cycle}>
          <header className="conversation-cycle-header">
            <MessageSquareReply size={15} />
            <span>
              {t("Discussion")} {cycle}
            </span>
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
                    {t("In reply to")}{" "}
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
                      {turn.recipients
                        .map((role) => t(recipientLabel(role)))
                        .join(", ")}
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
