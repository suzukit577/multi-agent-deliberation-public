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
    "架空の地域学習センターで夜間オンライン相談枠を本導入するか",
  scope: "次年度前半の学習相談。対面窓口の廃止は対象外",
  desired_output: "導入方針、運営条件、評価指標を含む実施判断",
  success_state:
    "利用者到達性を高めつつ、担当者の追加負荷を週6時間以内に抑える",
  decision_criteria: ["利用者到達性", "運営負荷", "費用対効果", "公平性"],
  constraints: ["追加予算は年120万円以内", "個人の相談内容を外部保存しない"],
  research_questions: [
    "夜間帯を希望する利用者はどの程度いるか",
    "相談担当者1人あたりの対応可能件数はどの程度か",
  ],
  selected_perspectives: ["finance", "operations", "customer"],
};

export const publicDemoEvidence: Evidence[] = [
  {
    id: "E1",
    title: "公開デモ用の架空利用調査",
    url: "https://example.com/demo/learning-support-survey",
    claim: "架空調査では回答者の34%が平日19時以降の相談枠を希望した",
    research_pass: 1,
    research_question_ids: ["RQ1"],
    source_domain: "example.com",
    retrieved_at: "2026-09-15T09:00:00Z",
  },
  {
    id: "E2",
    title: "公開デモ用の架空運営試算",
    url: "https://example.com/demo/learning-support-capacity",
    claim:
      "担当者2人で週8枠を運営した場合、準備を含む追加負荷は週5時間と試算した",
    research_pass: 1,
    research_question_ids: ["RQ2"],
    source_domain: "example.com",
    retrieved_at: "2026-09-15T09:00:00Z",
  },
];

export const publicDemoOptions: DecisionOption[] = [
  {
    id: "O1",
    name: "8週間の限定導入",
    summary: "週2日・各4枠で開始し、利用率と運営負荷を検証して本導入を判断する",
    advantages: ["需要を実測できる", "撤退条件を設定しやすい"],
    drawbacks: ["短期間では季節差を捉えにくい"],
    conditions: ["予約率50%以上", "追加負荷を週6時間以内に維持"],
    evidence_ids: ["E1", "E2"],
  },
  {
    id: "O2",
    name: "次年度から全面導入",
    summary: "平日すべてに夜間枠を設け、対面とオンラインを並行運営する",
    advantages: ["対象者への到達範囲が広い"],
    drawbacks: ["需要未確認のまま固定費が増える", "担当者配置の余裕が少ない"],
    conditions: ["追加採用または業務削減が必要"],
    evidence_ids: ["E1"],
  },
  {
    id: "O3",
    name: "現状維持",
    summary: "昼間の対面相談を維持し、案内方法だけを改善する",
    advantages: ["追加運営負荷が小さい"],
    drawbacks: ["夜間希望者の利用障壁が残る"],
    conditions: ["夜間需要への代替導線を用意"],
    evidence_ids: ["E1"],
  },
];

export const publicDemoIssues: DeliberationIssue[] = [
  {
    id: "I1",
    criterion: "利用者到達性",
    issue: "夜間枠が新規利用者へ届くか",
    decision_impact: "需要が弱ければ追加運営の根拠が成立しない",
    priority: "high",
    status: "resolved",
    raised_by: "customer",
    affected_option_ids: ["O1", "O2"],
    resolution: "8週間の予約率と新規利用者比率を本導入条件に設定した",
    evidence_ids: ["E1"],
    created_cycle: 1,
    updated_cycle: 2,
  },
  {
    id: "I2",
    criterion: "運営負荷",
    issue: "繁忙期にも週6時間以内で運営できるか",
    decision_impact: "上限を超える場合は通常業務を圧迫する",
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
    criterion: "公平性",
    issue: "オンラインを利用しにくい人への代替手段をどう保つか",
    decision_impact: "利用手段による支援格差が生じる可能性がある",
    priority: "medium",
    status: "accepted_risk",
    raised_by: "challenger",
    affected_option_ids: ["O1", "O2"],
    resolution: "対面枠を維持し、電話予約も受け付ける条件でリスクを受容した",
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
      criterion === "運営負荷" ? ("uncertain" as const) : ("tracked" as const),
    assessment:
      criterion === "運営負荷"
        ? "通常期の試算はあるが繁忙期は未検証"
        : "判断条件またはリスク受容として追跡済み",
    issue_ids: publicDemoIssues
      .filter((item) => item.criterion === criterion)
      .map((item) => item.id),
  })),
  overlap_warnings: [],
  clarity_warnings: [],
};

export const publicDemoSynthesis: Synthesis = {
  recommendation_id: "O1",
  recommendation: "停止条件付きで8週間の夜間オンライン相談を試行する",
  rationale:
    "需要を実測しながら運営負荷を制御でき、現状維持より到達性を検証しやすいため",
  evidence_ids: ["E1", "E2"],
  agreements: ["対面枠を維持する", "予約率と新規利用者比率を測る"],
  tradeoffs: ["検証速度と繁忙期データの不足"],
  open_questions: ["繁忙期にも追加負荷を週6時間以内へ抑えられるか"],
  needs_more_research: false,
  research_questions: [],
  issue_ledger: publicDemoIssues,
  issue_audit: issueAudit,
};

export const publicDemoBaseState: AgentState = {
  question: "架空の地域学習センターで夜間オンライン相談枠を本導入するか",
  context:
    "星見市にある架空の学習センターでは、平日日中の対面相談だけを提供しています。仕事や介護で昼間に来られない人向けに、夜間オンライン枠の導入を検討します。",
  input_constraints: publicDemoBrief.constraints,
  stakeholders: ["相談利用者", "相談担当者", "センター運営責任者"],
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
      reason: "夜間枠の需要を確認するため",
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
      reason: "運営負荷の上限を確認するため",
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
  research_summary: "夜間需要は確認できたが、繁忙期の運営負荷は未検証",
  research_warnings: ["公開デモ用の完全な架空データ"],
  options: publicDemoOptions,
  issue_ledger: publicDemoIssues,
  issue_audit: issueAudit,
  synthesis: publicDemoSynthesis,
};

export const publicDemoFinalReport: DecisionRecord = {
  title: "夜間オンライン相談枠の導入判断",
  recommendation: "停止条件付きで8週間の夜間オンライン相談を試行する",
  executive_summary:
    "週2日・各4枠で始め、予約率、新規利用者比率、追加負荷を毎週確認する。対面枠と電話予約は維持する。",
  rationale:
    "全面導入より負荷を制御しやすく、現状維持では確認できない夜間需要を実測できるため",
  recommended_option_id: "O1",
  criteria_assessment: [
    {
      criterion: "利用者到達性",
      assessment: "予約率と新規利用者比率で検証可能",
    },
    {
      criterion: "運営負荷",
      assessment: "週6時間を停止条件とし、繁忙期は残課題",
    },
    { criterion: "費用対効果", assessment: "年120万円の上限内で試行可能" },
    { criterion: "公平性", assessment: "対面枠と電話予約を維持" },
  ],
  options_considered: [
    {
      option_id: "O1",
      disposition: "採用",
      reason: "需要と負荷を限定条件で検証できる",
    },
    {
      option_id: "O2",
      disposition: "見送り",
      reason: "需要未確認のまま固定費と負荷が増える",
    },
    {
      option_id: "O3",
      disposition: "見送り",
      reason: "夜間希望者の利用障壁が残る",
    },
  ],
  supporting_evidence_ids: ["E1", "E2"],
  dissenting_views: ["繁忙期データを取得してから試行すべきという慎重意見"],
  assumptions_and_risks: [
    "通常期の運営試算を前提としており、繁忙期の負荷は未検証",
  ],
  remaining_questions: ["繁忙期にも追加負荷を週6時間以内へ抑えられるか"],
  action_items: [
    {
      action: "週2日・各4枠の予約ページを準備する",
      owner: "運営担当",
      timing: "開始2週間前",
    },
    {
      action: "予約率、新規利用者比率、対応時間を毎週集計する",
      owner: "分析担当",
      timing: "試行中",
    },
    {
      action: "8週終了時に本導入または停止を判断する",
      owner: "運営責任者",
      timing: "試行終了週",
    },
  ],
};
