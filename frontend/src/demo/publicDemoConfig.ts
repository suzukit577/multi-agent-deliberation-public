import type { RuntimeConfig } from "../domain/runtime";

// ライブ設定を取得しないデモでも同じ表示契約を通すため、公開可能な値だけを固定する
export const publicDemoConfig: RuntimeConfig = {
  defaults: {
    profile: "standard",
    reasoning_effort: "low",
    model: "gpt-demo",
  },
  profiles: {
    standard: {
      label: "標準",
      description: "調査と再設計を含む標準的な検討",
      reviewer_count: 3,
      min_deliberation_cycles: 2,
      max_deliberation_cycles: 3,
      max_research_passes: 2,
      max_human_continuations: 2,
    },
  },
  openai_models: {
    "gpt-demo": {
      label: "公開デモ",
      description: "固定fixtureの表示用モデル名",
    },
  },
  reasoning_options: { low: "バランス" },
  perspectives: {
    finance: { label: "財務", mandate: "費用対効果と予算条件を検証" },
    operations: { label: "運用", mandate: "実施体制と継続可能性を検証" },
    customer: { label: "利用者", mandate: "利用者の到達性と体験を検証" },
  },
  examples: {},
  limits: { question: 1200, context: 6000, feedback: 1000 },
};
