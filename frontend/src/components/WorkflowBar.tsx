import { Check, Circle, LoaderCircle } from "lucide-react";

import type { AgentRole, DiscussionView } from "../domain/runtime";
import { progressFor } from "../utils";

interface WorkflowStep {
  key: string;
  label: string;
  roles: AgentRole[];
}

const steps: WorkflowStep[] = [
  { key: "brief", label: "前提整理", roles: ["facilitator_brief"] },
  { key: "research", label: "調査", roles: ["researcher"] },
  { key: "options", label: "選択肢", roles: ["strategist"] },
  {
    key: "review",
    label: "検証",
    roles: [
      "review_panel",
      "challenger",
      "strategist_response",
      "facilitator_synthesis",
    ],
  },
  { key: "decision", label: "確認", roles: [] },
  { key: "record", label: "記録", roles: ["decision_editor"] },
];

export function WorkflowBar({ discussion }: { discussion: DiscussionView }) {
  /** 再調査cycleの回数ではなく、意思決定工程の現在地を安定した段階で示す */
  const completed = new Set(discussion.messages.map((message) => message.role));
  return (
    <section className="workflow-bar" aria-label="検討の進行状況">
      <div
        className="workflow-progress"
        style={{ width: `${progressFor(discussion)}%` }}
      />
      {steps.map((step) => {
        const current =
          (discussion.active_role &&
            step.roles.includes(discussion.active_role)) ||
          (step.key === "brief" && discussion.status === "waiting_brief") ||
          (step.key === "decision" && discussion.status === "waiting_decision");
        const done =
          discussion.status === "complete" ||
          step.roles.some((role) => completed.has(role)) ||
          (step.key === "decision" && completed.has("decision_editor"));
        return (
          <div
            className={`workflow-step ${done ? "done" : ""} ${current ? "current" : ""}`}
            key={step.key}
          >
            <span>
              {current ? (
                <LoaderCircle size={14} className="spin" />
              ) : done ? (
                <Check size={14} />
              ) : (
                <Circle size={10} />
              )}
            </span>
            <small>{step.label}</small>
          </div>
        );
      })}
    </section>
  );
}
