import { ArrowRight, ChevronDown, Sparkles } from "lucide-react";
import { FormEvent, useId, useState } from "react";

import type { CreateDiscussion, RuntimeConfig } from "../domain/runtime";
import { CUSTOM_MODEL, RunSettings } from "./RunSettings";

function lines(value: string): string[] {
  /** 複数行入力を、APIへ渡す空要素のない項目配列へ変換する */
  return value
    .split("\n")
    .map((item) => item.trim())
    .filter(Boolean);
}

export function StartView({
  config,
  busy,
  onStart,
}: {
  config: RuntimeConfig;
  busy: boolean;
  onStart: (payload: CreateDiscussion) => Promise<void>;
}) {
  /** 意思決定intakeと詳細なOpenAI設定を、開始前の1画面で確定する */
  const noticeId = useId();
  const [question, setQuestion] = useState("");
  const [context, setContext] = useState("");
  const [constraints, setConstraints] = useState("");
  const [stakeholders, setStakeholders] = useState("");
  const [profile, setProfile] = useState(config.defaults.profile);
  const [reasoning, setReasoning] = useState(config.defaults.reasoning_effort);
  const defaultIsPreset = config.defaults.model in config.openai_models;
  const [modelChoice, setModelChoice] = useState(
    defaultIsPreset ? config.defaults.model : CUSTOM_MODEL,
  );
  const [customModel, setCustomModel] = useState(
    defaultIsPreset ? "" : config.defaults.model,
  );
  const [webSearch, setWebSearch] = useState(true);
  const [example, setExample] = useState("");

  const selectedModel =
    modelChoice === CUSTOM_MODEL ? customModel.trim() : modelChoice;

  function selectExample(value: string) {
    /** 例題のラベルを意思決定質問、本文を背景へ分けて構造化intakeを保つ */
    setExample(value);
    if (!value) return;
    setQuestion(config.examples[value].label);
    setContext(config.examples[value].theme);
  }

  async function submit(event: FormEvent) {
    /** 表示状態を、実行中に固定されるDecisionCreateへ変換する */
    event.preventDefault();
    if (!question.trim() || !selectedModel) return;
    await onStart({
      question: question.trim(),
      context: context.trim(),
      constraints: lines(constraints),
      stakeholders: lines(stakeholders),
      run_profile: profile,
      model: selectedModel,
      reasoning_effort: reasoning,
      web_search_enabled: webSearch,
    });
  }

  return (
    <main className="start-layout">
      <form className="theme-workspace" onSubmit={submit}>
        <div className="section-heading">
          <div>
            <span className="eyebrow">新しい検討</span>
            <h1 id="decision-question-label">何を決めますか？</h1>
          </div>
          <span className="char-count">
            {question.length} / {config.limits.question}
          </span>
        </div>
        <textarea
          className="theme-input decision-question"
          aria-labelledby="decision-question-label"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          maxLength={config.limits.question}
          placeholder="例: 新しいサービスをどの市場へ展開するか"
          required
          autoFocus
        />
        <label className="field">
          <span>背景</span>
          <textarea
            value={context}
            onChange={(event) => setContext(event.target.value)}
            maxLength={config.limits.context}
            rows={6}
            placeholder="現状、既に試したこと、判断が必要になった理由"
          />
        </label>
        <div className="intake-grid">
          <label className="field">
            <span>制約</span>
            <textarea
              value={constraints}
              onChange={(event) => setConstraints(event.target.value)}
              rows={4}
              placeholder="1行に1件"
            />
          </label>
          <label className="field">
            <span>関係者</span>
            <textarea
              value={stakeholders}
              onChange={(event) => setStakeholders(event.target.value)}
              rows={4}
              placeholder="1行に1件"
            />
          </label>
        </div>
        <label className="field compact-field">
          <span>例題</span>
          <span className="select-wrap">
            <select
              value={example}
              onChange={(event) => selectExample(event.target.value)}
            >
              <option value="">選択してください</option>
              {Object.entries(config.examples).map(([id, item]) => (
                <option key={id} value={id}>
                  {item.label}
                </option>
              ))}
            </select>
            <ChevronDown size={15} />
          </span>
        </label>
        <p className="start-notice" id={noticeId}>
          入力内容と途中の検討結果をOpenAI
          APIへ送信し、このPCのSQLiteに平文で保存します。
          {webSearch
            ? "モデルの利用とWeb検索には料金がかかります。"
            : "Web検索をオフにしてもモデルの利用料がかかります。"}
          個人情報や機密情報は入力しないでください。
        </p>
        <footer className="start-footer">
          <span>
            {config.profiles[profile]?.label} /{" "}
            {webSearch ? "Web検索あり" : "Web検索なし"}
          </span>
          <button
            className="primary-button"
            disabled={busy || !question.trim() || !selectedModel}
            aria-describedby={noticeId}
            type="submit"
          >
            <Sparkles size={17} />
            {busy ? "開始中..." : "検討を始める"}
            <ArrowRight size={17} />
          </button>
        </footer>
      </form>

      <RunSettings
        config={config}
        profile={profile}
        onProfileChange={setProfile}
        reasoning={reasoning}
        onReasoningChange={setReasoning}
        modelChoice={modelChoice}
        onModelChoiceChange={setModelChoice}
        customModel={customModel}
        onCustomModelChange={setCustomModel}
        webSearch={webSearch}
        onWebSearchChange={setWebSearch}
      />
    </main>
  );
}
