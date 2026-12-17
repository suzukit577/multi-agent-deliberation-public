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
          送信プロンプト
        </summary>
        <div className="prompt-parts">
          {Object.entries(prompt).map(([name, content]) => (
            <section key={name} className="prompt-part">
              <span>{name === "system" ? "システム指示" : "ユーザー入力"}</span>
              <pre>{content}</pre>
            </section>
          ))}
        </div>
      </details>
      <details className="inspector">
        <summary>
          <Braces size={15} />
          構造化出力ログ
        </summary>
        <pre className="raw-output">
          {rawOutput ||
            (generating
              ? "構造化出力を生成しています..."
              : "記録された出力はありません。")}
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
            <span className="round-label">検討 {message.round}</span>
          )}
        </div>
        <span className="elapsed">{message.elapsed.toFixed(1)}秒</span>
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
              ? "生成上限に達したため、完全な構造化出力を取得できませんでした。代替結果を表示しています。"
              : "構造化出力を解釈できなかったため、代替結果を表示しています。"}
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
          {round > 0 && <span className="round-label">検討 {round}</span>}
        </div>
        <span className="generating" role="status" aria-live="polite">
          <span className="pulse-dot" />
          生成中
        </span>
      </header>
      <div className="live-response">
        <div className="live-response-header">
          <span>生成中の応答</span>
          <small>{output.length.toLocaleString()}文字</small>
        </div>
        <pre aria-label="生成中のエージェント応答">
          {output || "応答を待っています..."}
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
      <span>検討の準備をしています...</span>
    </div>
  );
}
