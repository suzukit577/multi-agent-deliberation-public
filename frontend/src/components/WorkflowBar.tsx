import { Check, Circle, LoaderCircle } from "lucide-react";

import type { AgentRole, DiscussionView } from "../domain/runtime";
import { progressFor } from "../utils";

interface WorkflowStep {
  key: string;
  label: string;
  roles: AgentRole[];
}

const steps: WorkflowStep[] = [
  { key: "brief", label: "Brief", roles: ["facilitator_brief"] },
  { key: "research", label: "Research", roles: ["researcher"] },
  { key: "options", label: "Options", roles: ["strategist"] },
  {
    key: "review",
    label: "Review",
    roles: [
      "review_panel",
      "challenger",
      "strategist_response",
      "facilitator_synthesis",
    ],
  },
  { key: "decision", label: "Decision", roles: [] },
  { key: "record", label: "Record", roles: ["decision_editor"] },
];

export function WorkflowBar({ discussion }: { discussion: DiscussionView }) {
  /** 再調査cycleの回数ではなく、意思決定工程の現在地を安定した段階で示す */
  const completed = new Set(discussion.messages.map((message) => message.role));
  return (
    <section className="workflow-bar" aria-label="Progress">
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
