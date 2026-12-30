import { useText } from "../language";
import { CornerDownRight, UserRound } from "lucide-react";

import type { HumanDirective } from "../domain/deliberation";

/** Show new instructions first so readers can review the constraints passed to later agents. */
export function HumanDirectiveHistory({
  directives,
}: {
  directives: HumanDirective[];
}) {
  const t = useText();
  if (!directives.length) return null;
  const newestFirst = [...directives].reverse();

  return (
    <details className="state-disclosure human-directives">
      <summary>
        <span>
          <UserRound size={16} />
          {t("Instructions from the reviewer")}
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
                {index === 0
                  ? t("Latest")
                  : `Review ${directive.created_cycle}`}
              </strong>
            </header>
            <p>{directive.instruction}</p>
            {!!directive.target_issue_ids.length && (
              <footer>
                <CornerDownRight size={13} />
                {t("Selected issues")} {directive.target_issue_ids.join(", ")}
              </footer>
            )}
          </article>
        ))}
      </div>
    </details>
  );
}
