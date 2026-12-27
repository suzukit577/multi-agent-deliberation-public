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
  /** 色だけに依存せず、各責務をアイコンとラベルの組で識別可能にする */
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
  /** 実入力とraw出力を監査用に残し、通常の判断画面からは折りたたむ */
  return (
    <div className="inspectors">
      <details className="inspector">
        <summary>
          <TerminalSquare size={15} />
          Prompt sent
        </summary>
        <div className="prompt-parts">
          {Object.entries(prompt).map(([name, content]) => {
            // 専門レビューでは視点名付きのキーを使う。監査用の本文は送信内容のまま表示する
            const isSystem = name === "system" || name.endsWith(" system");
            const perspective = name.replace(/(?:^| )(?:system|user)$/, "");
            const japaneseInstructions =
              isSystem && /\p{Script=Hiragana}/u.test(content);
            return (
              <section key={name} className="prompt-part">
                <span>
                  {perspective && `${perspective} — `}
                  {isSystem ? "System instructions" : "User input"}
                  {japaneseInstructions && " (Japanese)"}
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
          Structured output
        </summary>
        <pre className="raw-output">
          {rawOutput ||
            (generating
              ? "Generating structured output…"
              : "No output recorded.")}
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
  /** 確定済み出力を、監査情報と役割固有の解釈済み表示へ分ける */
  const incomplete = message.metrics.output_incomplete === true;
  const usedFallback = message.metrics.structured_ok === false;
  return (
    <article className={`agent-entry agent-entry-${message.role}`}>
      <header className="agent-entry-header">
        <div>
          <RoleMark role={message.role} />
          <span className="agent-name">{roleLabels[message.role]}</span>
          {message.round > 0 && (
            <span className="round-label">Review {message.round}</span>
          )}
        </div>
        <span className="elapsed">{message.elapsed.toFixed(1)} s</span>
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
              ? "The model reached its output limit before finishing the structured response. Showing a fallback result."
              : "Could not parse the structured response. Showing a fallback result."}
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
  /** SSE差分を本文として見せ、進行確認のために監査ログを開く必要をなくす */
  return (
    <article className={`agent-entry active-agent agent-entry-${role}`}>
      <header className="agent-entry-header">
        <div>
          <RoleMark role={role} />
          <span className="agent-name">{roleLabels[role]}</span>
          {round > 0 && <span className="round-label">Review {round}</span>}
        </div>
        <span className="generating" role="status" aria-live="polite">
          <span className="pulse-dot" />
          Generating
        </span>
      </header>
      <div className="live-response">
        <div className="live-response-header">
          <span>Response in progress</span>
          <small>{output.length.toLocaleString()} characters</small>
        </div>
        <pre aria-label="Live agent response">
          {output || "Waiting for a response…"}
        </pre>
      </div>
      <PromptInspector prompt={prompt} rawOutput={output} generating />
    </article>
  );
}

export function EmptyRunState() {
  /** worker開始直後の空白を明示し、画面が停止したように見えることを防ぐ */
  return (
    <div className="pending-run" aria-live="polite">
      <ScrollText size={18} />
      <span>Preparing the discussion…</span>
    </div>
  );
}
