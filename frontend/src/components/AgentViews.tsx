import { useText } from "../language";
import {
  Braces,
  ClipboardCheck,
  FileCheck2,
  Lightbulb,
  Scale,
  Search,
  ScrollText,
  ShieldAlert,
  TerminalSquare,
  TriangleAlert,
  UsersRound,
} from "lucide-react";
import type { ComponentType } from "react";

import type { AgentMessage, AgentRole } from "../domain/runtime";
import { roleLabels } from "../utils";
import { DeliberationContent } from "./DeliberationContent";

const roleIcons: Record<AgentRole, ComponentType<{ size?: number }>> = {
  facilitator_brief: ClipboardCheck,
  researcher: Search,
  strategist: Lightbulb,
  strategist_response: Lightbulb,
  review_panel: UsersRound,
  challenger: ShieldAlert,
  facilitator_synthesis: Scale,
  decision_editor: FileCheck2,
};

function RoleMark({ role }: { role: AgentRole }) {
  /** Pair each role icon with a label so color is optional. */
  const Icon = roleIcons[role];
  return (
    <span className={`role-mark role-${role}`} aria-hidden="true">
      <Icon size={17} />
    </span>
  );
}

export function PromptInspector({
  prompt,
  rawOutput,
  generating = false,
}: {
  prompt: Record<string, string>;
  rawOutput?: string;
  generating?: boolean;
}) {
  const t = useText();
  /** Keep the exact input and raw output available in the collapsed audit section. */
  return (
    <div className="inspectors">
      <details className="inspector">
        <summary>
          <TerminalSquare size={15} />
          {t("Prompt sent")}
        </summary>
        <div className="prompt-parts">
          {Object.entries(prompt).map(([name, content]) => {
            // Use the review perspective in the key. Keep the submitted text intact in the audit view.
            const isSystem = name === "system" || name.endsWith(" system");
            const perspective = name.replace(/(?:^| )(?:system|user)$/, "");
            const japaneseInstructions =
              isSystem && /\p{Script=Hiragana}/u.test(content);
            return (
              <section key={name} className="prompt-part">
                <span>
                  {perspective && `${perspective} — `}
                  {isSystem ? t("System instructions") : t("User input")}
                  {japaneseInstructions && t(" (Japanese)")}
                </span>
                <pre lang={japaneseInstructions ? "ja" : undefined}>
                  {content}
                </pre>
              </section>
            );
          })}
        </div>
      </details>
      <details className="inspector">
        <summary>
          <Braces size={15} />
          {t("Structured output")}
        </summary>
        <pre className="raw-output">
          {rawOutput ||
            (generating
              ? t("Generating structured output…")
              : t("No output recorded."))}
        </pre>
      </details>
    </div>
  );
}

export function AgentMessageView({
  message,
  hideContent = false,
}: {
  message: AgentMessage;
  hideContent?: boolean;
}) {
  const t = useText();
  /** Separate the audit trail from the role-specific rendering of a completed response. */
  const incomplete = message.metrics.output_incomplete === true;
  const usedFallback = message.metrics.structured_ok === false;
  return (
    <article className={`agent-entry agent-entry-${message.role}`}>
      <header className="agent-entry-header">
        <div>
          <RoleMark role={message.role} />
          <span className="agent-name">{t(roleLabels[message.role])}</span>
          {message.round > 0 && (
            <span className="round-label">
              {t("Review")} {message.round}
            </span>
          )}
        </div>
        <span className="elapsed">
          {message.elapsed.toFixed(1)} {t("s")}
        </span>
      </header>
      <PromptInspector
        prompt={message.input_prompt}
        rawOutput={message.raw_output}
      />
      {(incomplete || usedFallback) && (
        <div className="agent-output-warning" role="status">
          <TriangleAlert size={16} />
          <span>
            {incomplete
              ? t(
                  "The model reached its output limit before finishing the structured response. Showing a fallback result.",
                )
              : t(
                  "Could not parse the structured response. Showing a fallback result.",
                )}
          </span>
        </div>
      )}
      {!hideContent && (
        <div className="agent-output">
          <DeliberationContent role={message.role} content={message.content} />
        </div>
      )}
    </article>
  );
}

export function ActiveAgent({
  role,
  round,
  prompt,
  output,
}: {
  role: AgentRole;
  round: number;
  prompt: Record<string, string>;
  output: string;
}) {
  const t = useText();
  /** Show incremental SSE updates without requiring readers to open the audit log. */
  return (
    <article className={`agent-entry active-agent agent-entry-${role}`}>
      <header className="agent-entry-header">
        <div>
          <RoleMark role={role} />
          <span className="agent-name">{t(roleLabels[role])}</span>
          {round > 0 && (
            <span className="round-label">
              {t("Review")} {round}
            </span>
          )}
        </div>
        <span className="generating" role="status" aria-live="polite">
          <span className="pulse-dot" />
          {t("Generating")}
        </span>
      </header>
      <div className="live-response">
        <div className="live-response-header">
          <span>{t("Response in progress")}</span>
          <small>
            {output.length.toLocaleString()} {t("characters")}
          </small>
        </div>
        <pre aria-label={t("Live agent response")}>
          {output || t("Waiting for a response…")}
        </pre>
      </div>
      <PromptInspector prompt={prompt} rawOutput={output} generating />
    </article>
  );
}

export function EmptyRunState() {
  const t = useText();
  /** Explain the pause between worker startup and the first response. */
  return (
    <div className="pending-run" aria-live="polite">
      <ScrollText size={18} />
      <span>{t("Preparing the discussion…")}</span>
    </div>
  );
}
