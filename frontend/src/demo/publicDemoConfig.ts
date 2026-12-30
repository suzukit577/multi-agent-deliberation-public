import type { RuntimeConfig } from "../domain/runtime";

// Use only public fixture values to satisfy the same display contract without fetching live settings.
export const publicDemoConfig: RuntimeConfig = {
  defaults: {
    profile: "standard",
    reasoning_effort: "low",
    model: "gpt-demo",
  },
  profiles: {
    standard: {
      label: "Standard",
      description: "Research and revision",
      reviewer_count: 3,
      min_deliberation_cycles: 2,
      max_deliberation_cycles: 3,
      max_research_passes: 2,
      max_human_continuations: 2,
    },
  },
  openai_models: {
    "gpt-demo": {
      label: "Public demo",
      description: "Display name for the demo model",
    },
  },
  reasoning_options: { low: "Balanced" },
  perspectives: {
    finance: {
      label: "Finance",
      mandate: "Check costs, benefits and budget limits",
    },
    operations: {
      label: "Operations",
      mandate: "Check staffing and sustainability",
    },
    customer: { label: "Users", mandate: "Assess access and user experience" },
  },
  examples: {},
  limits: { question: 1200, context: 6000, feedback: 1000 },
};
