import type {
  AgentState,
  DecisionBrief,
  DecisionOption,
  DecisionRecord,
  DeliberationIssue,
  Evidence,
  Synthesis,
} from "../domain/deliberation";

export const publicDemoBrief: DecisionBrief = {
  decision_statement:
    "Should a fictional community learning center offer evening consultations online on a permanent basis?",
  scope:
    "Learning consultations in the first half of the next fiscal year. Closing the in-person desk is outside the scope.",
  desired_output:
    "A decision covering the rollout, operating conditions and evaluation measures",
  success_state:
    "Reach more people while keeping extra work within six hours per week",
  decision_criteria: ["Access", "Workload", "Value for money", "Equity"],
  constraints: [
    "Cap additional spending at ¥1.2 million per year",
    "Keep personal consultation details out of external storage",
  ],
  research_questions: [
    "How many people want evening appointments?",
    "How many consultations can each adviser handle?",
  ],
  selected_perspectives: ["finance", "operations", "customer"],
};

export const publicDemoEvidence: Evidence[] = [
  {
    id: "E1",
    title: "Fictional user survey",
    url: "https://example.com/demo/learning-support-survey",
    claim:
      "In the fictional survey, 34% of respondents preferred weekday appointments after 7 p.m.",
    research_pass: 1,
    research_question_ids: ["RQ1"],
    source_domain: "example.com",
    retrieved_at: "2026-09-15T09:00:00Z",
  },
  {
    id: "E2",
    title: "Fictional staffing estimate",
    url: "https://example.com/demo/learning-support-capacity",
    claim:
      "Two advisers covering eight weekly slots would need an estimated five extra hours a week, including preparation.",
    research_pass: 1,
    research_question_ids: ["RQ2"],
    source_domain: "example.com",
    retrieved_at: "2026-09-15T09:00:00Z",
  },
];

export const publicDemoOptions: DecisionOption[] = [
  {
    id: "O1",
    name: "Eight-week pilot",
    summary:
      "Offer four slots on each of two evenings a week. Measure use and workload before deciding whether to expand.",
    advantages: ["Measures actual demand", "Easy to define when to stop"],
    drawbacks: ["Eight weeks may miss seasonal variation"],
    conditions: [
      "Book at least 50% of available slots",
      "Keep extra work within six hours a week",
    ],
    evidence_ids: ["E1", "E2"],
  },
  {
    id: "O2",
    name: "Full rollout next fiscal year",
    summary:
      "Offer online appointments every weekday evening while keeping in-person sessions.",
    advantages: ["Reaches more people"],
    drawbacks: [
      "Increases fixed costs before demand is known",
      "Little flexibility in staffing",
    ],
    conditions: ["Hire more staff or reduce other work"],
    evidence_ids: ["E1"],
  },
  {
    id: "O3",
    name: "Keep current hours",
    summary:
      "Keep daytime in-person sessions and improve how people hear about them.",
    advantages: ["Little extra work"],
    drawbacks: ["People who need evening access still face barriers"],
    conditions: ["Provide another way to get help in the evening"],
    evidence_ids: ["E1"],
  },
];

export const publicDemoIssues: DeliberationIssue[] = [
  {
    id: "I1",
    criterion: "Access",
    issue: "Will evening appointments reach new users?",
    decision_impact: "Weak demand would undermine the case for extra hours.",
    priority: "high",
    status: "resolved",
    raised_by: "customer",
    affected_option_ids: ["O1", "O2"],
    resolution:
      "Use the booking rate and share of first-time users over eight weeks to decide whether to expand.",
    evidence_ids: ["E1"],
    created_cycle: 1,
    updated_cycle: 2,
  },
  {
    id: "I2",
    criterion: "Workload",
    issue: "Can staff stay within six extra hours a week during peak season?",
    decision_impact: "Exceeding the cap would disrupt regular work.",
    priority: "high",
    status: "open",
    raised_by: "operations",
    affected_option_ids: ["O1", "O2"],
    resolution: "",
    evidence_ids: ["E2"],
    created_cycle: 1,
    updated_cycle: 2,
  },
  {
    id: "I3",
    criterion: "Equity",
    issue: "How can people who struggle with online access still get help?",
    decision_impact:
      "Access to support may depend on the technology available to a user.",
    priority: "medium",
    status: "accepted_risk",
    raised_by: "challenger",
    affected_option_ids: ["O1", "O2"],
    resolution:
      "Accept the risk on condition that in-person sessions and phone booking remain available.",
    evidence_ids: [],
    created_cycle: 1,
    updated_cycle: 2,
  },
];

const issueAudit = {
  status: "ready" as const,
  criterion_coverage: publicDemoBrief.decision_criteria.map((criterion) => ({
    criterion,
    status:
      criterion === "Workload" ? ("uncertain" as const) : ("tracked" as const),
    assessment:
      criterion === "Workload"
        ? "We have estimates for ordinary weeks only. Peak-season demand on staff is unknown."
        : "Tracked as a decision condition or an accepted risk",
    issue_ids: publicDemoIssues
      .filter((item) => item.criterion === criterion)
      .map((item) => item.id),
  })),
  overlap_warnings: [],
  clarity_warnings: [],
};

export const publicDemoSynthesis: Synthesis = {
  recommendation_id: "O1",
  recommendation:
    "Run an eight-week pilot of evening online consultations with a stopping rule.",
  rationale:
    "The pilot measures demand while limiting extra work and reveals more about access than current hours can.",
  evidence_ids: ["E1", "E2"],
  agreements: [
    "Keep in-person appointments",
    "Measure bookings and the share of first-time users",
  ],
  tradeoffs: ["Faster feedback at the cost of missing peak-season data"],
  open_questions: [
    "Can staff keep extra work within six hours a week during peak season?",
  ],
  needs_more_research: false,
  research_questions: [],
  issue_ledger: publicDemoIssues,
  issue_audit: issueAudit,
};

export const publicDemoBaseState: AgentState = {
  question:
    "Should a fictional community learning center offer evening consultations online on a permanent basis?",
  context:
    "The fictional Hoshimi Learning Center currently offers in-person consultations during weekday business hours. It is considering online evening appointments for people who work or care for others during the day.",
  input_constraints: publicDemoBrief.constraints,
  stakeholders: ["People seeking advice", "Advisers", "Center manager"],
  model: "gpt-demo",
  reasoning_effort: "low",
  run_profile: "standard",
  web_search_enabled: false,
  reviewer_count: 3,
  min_deliberation_cycles: 2,
  max_deliberation_cycles: 3,
  deliberation_cycles: 1,
  research_passes: 1,
  max_research_passes: 2,
  human_continuations: 0,
  max_human_continuations: 2,
  brief: publicDemoBrief,
  human_directives: [],
  research_backlog: [
    {
      id: "RQ1",
      question: publicDemoBrief.research_questions[0],
      reason: "Estimate demand for evening sessions",
      priority: "high",
      status: "answered",
      issue_ids: ["I1"],
      feedback_ids: [],
      evidence_ids: ["E1"],
      created_cycle: 0,
      last_research_pass: 1,
    },
    {
      id: "RQ2",
      question: publicDemoBrief.research_questions[1],
      reason: "Check the workload cap",
      priority: "high",
      status: "answered",
      issue_ids: ["I2"],
      feedback_ids: ["F1"],
      evidence_ids: ["E2"],
      created_cycle: 0,
      last_research_pass: 1,
    },
  ],
  evidence: publicDemoEvidence,
  research_summary:
    "The survey suggests evening demand. Peak-season workload is untested.",
  research_warnings: ["Fictional data created for the public demo"],
  options: publicDemoOptions,
  issue_ledger: publicDemoIssues,
  issue_audit: issueAudit,
  synthesis: publicDemoSynthesis,
};

export const publicDemoFinalReport: DecisionRecord = {
  title: "Should we offer evening consultations online?",
  recommendation:
    "Run an eight-week pilot of evening online consultations with a stopping rule.",
  executive_summary:
    "Start with four appointments on each of two evenings a week. Track bookings, first-time users and extra staff hours weekly. Keep in-person sessions and phone booking.",
  rationale:
    "A pilot limits workload more effectively than a full rollout and measures evening demand that daytime appointments cannot reveal.",
  recommended_option_id: "O1",
  criteria_assessment: [
    {
      criterion: "Access",
      assessment: "Track the booking rate and the share of first-time users.",
    },
    {
      criterion: "Workload",
      assessment:
        "Set a six-hour weekly stopping threshold. Peak-season workload is still unknown.",
    },
    {
      criterion: "Value for money",
      assessment: "The pilot fits within the annual ¥1.2 million limit.",
    },
    {
      criterion: "Equity",
      assessment: "Keep in-person sessions and phone booking.",
    },
  ],
  options_considered: [
    {
      option_id: "O1",
      disposition: "Selected",
      reason: "Measures demand and workload on a limited scale.",
    },
    {
      option_id: "O2",
      disposition: "Deferred",
      reason: "Increases fixed costs and workload before demand is known.",
    },
    {
      option_id: "O3",
      disposition: "Deferred",
      reason: "People who need evening access still face barriers",
    },
  ],
  supporting_evidence_ids: ["E1", "E2"],
  dissenting_views: [
    "One reviewer would wait for peak-season data before starting.",
  ],
  assumptions_and_risks: [
    "The estimate assumes a normal week. Peak-season workload is untested.",
  ],
  remaining_questions: [
    "Can staff keep extra work within six hours a week during peak season?",
  ],
  action_items: [
    {
      action: "Set up booking for four slots on each of two evenings per week.",
      owner: "Operations team",
      timing: "Two weeks before launch",
    },
    {
      action:
        "Report booking rates, the share of first-time users and staff hours each week.",
      owner: "Analyst",
      timing: "During the pilot",
    },
    {
      action:
        "Decide after eight weeks whether to roll out the service or stop.",
      owner: "Center manager",
      timing: "Final week of the pilot",
    },
  ],
};
