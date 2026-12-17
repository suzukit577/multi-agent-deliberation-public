import { Activity, Radio } from "lucide-react";

import type { AgentMessage, DiscussionView } from "../domain/runtime";
import { messagesByRound } from "../utils";
import { ActiveAgent, AgentMessageView, EmptyRunState } from "./AgentViews";
import { DeliberationThread } from "./DeliberationThread";

/** 確定済みのagent出力をcycle単位でまとめ、生成中の出力と分離して表示する */
function CycleHistory({ messages }: { messages: AgentMessage[] }) {
  const cycles = messagesByRound(messages);
  if (!cycles.size) return null;
  return (
    <section className="history-section" aria-label="Completed discussion">
      {[...cycles.entries()].map(([cycle, items]) => (
        <section className="round-block" key={cycle}>
          <header className="round-header">
            <span>Review {cycle}</span>
            <span>{items.length}</span>
          </header>
          {items.map((message, index) => (
            <AgentMessageView
              key={`${message.role}-${cycle}-${index}`}
              message={message}
            />
          ))}
        </section>
      ))}
    </section>
  );
}

/** 生成中の担当を先頭へ置き、確定済みログを同じ領域で時系列表示する */
export function AgentActivityPanel({
  discussion,
}: {
  discussion: DiscussionView;
}) {
  const briefMessage = discussion.messages.find(
    (message) => message.role === "facilitator_brief",
  );
  const recordMessage = discussion.messages.findLast(
    (message) => message.role === "decision_editor",
  );
  const isRunning = ["starting", "running"].includes(discussion.status);
  const turns = discussion.state?.deliberation_turns || [];
  const feedbackItems = discussion.state?.feedback_items || [];

  return (
    <section className="workspace-column workspace-activity">
      <header className="workspace-column-header">
        <div>
          <Activity size={18} />
          <h2>Agent discussion</h2>
        </div>
        {isRunning && (
          <span className="workspace-live-label">
            <Radio size={13} />
            Running
          </span>
        )}
      </header>
      <div className="workspace-column-body">
        {discussion.active_role ? (
          <ActiveAgent
            role={discussion.active_role}
            round={discussion.active_round}
            prompt={discussion.active_prompt}
            output={discussion.active_output}
          />
        ) : isRunning ? (
          <EmptyRunState />
        ) : null}
        <DeliberationThread turns={turns} feedbackItems={feedbackItems} />
        <details className="agent-history" open={!turns.length}>
          <summary>Agent output and audit log</summary>
          <div className="agent-history-body">
            {briefMessage && (
              <AgentMessageView message={briefMessage} hideContent />
            )}
            <CycleHistory messages={discussion.messages} />
            {recordMessage && (
              <AgentMessageView message={recordMessage} hideContent />
            )}
          </div>
        </details>
      </div>
    </section>
  );
}
