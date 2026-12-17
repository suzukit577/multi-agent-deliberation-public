import { CornerDownRight, UserRound } from "lucide-react";

import type { HumanDirective } from "../domain/deliberation";

/** 追加指示を最新順に並べ、後続agentへ引き継がれた条件を監査可能にする */
export function HumanDirectiveHistory({
  directives,
}: {
  directives: HumanDirective[];
}) {
  if (!directives.length) return null;
  const newestFirst = [...directives].reverse();

  return (
    <details className="state-disclosure human-directives">
      <summary>
        <span>
          <UserRound size={16} />
          Instructions from the reviewer
        </span>
        <small>{directives.length}</small>
      </summary>
      <div className="human-directive-list">
        {newestFirst.map((directive, index) => (
          <article
            className={index === 0 ? "human-directive-latest" : ""}
            key={directive.id}
          >
            <header>
              <span>{directive.id}</span>
              <strong>
                {index === 0 ? "Latest" : `Review ${directive.created_cycle}`}
              </strong>
            </header>
            <p>{directive.instruction}</p>
            {!!directive.target_issue_ids.length && (
              <footer>
                <CornerDownRight size={13} />
                Selected issues {directive.target_issue_ids.join(", ")}
              </footer>
            )}
          </article>
        ))}
      </div>
    </details>
  );
}
