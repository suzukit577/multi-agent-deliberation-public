import { useText } from "../language";
import { ArrowRight, ChevronDown, Sparkles } from "lucide-react";
import { FormEvent, useId, useState } from "react";

import type { CreateDiscussion, RuntimeConfig } from "../domain/runtime";
import { CUSTOM_MODEL, RunSettings } from "./RunSettings";

function lines(value: string): string[] {
  /** Convert multiple lines to an API array without empty items. */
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
  const t = useText();
  /** Review the inputs and advanced OpenAI settings together before starting. */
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
    /** Use the example label as the question and its body as the background. */
    setExample(value);
    if (!value) return;
    setQuestion(config.examples[value].label);
    setContext(config.examples[value].theme);
  }

  async function submit(event: FormEvent) {
    /** Convert the form into the DecisionCreate record for this run. */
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
            <span className="eyebrow">{t("New discussion")}</span>
            <h1 id="decision-question-label">
              {t("What do you need to decide?")}
            </h1>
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
          placeholder={t("For example, which market should we enter first?")}
          required
          autoFocus
        />
        <label className="field">
          <span>{t("Background")}</span>
          <textarea
            value={context}
            onChange={(event) => setContext(event.target.value)}
            maxLength={config.limits.context}
            rows={6}
            placeholder={t(
              "Describe the situation, what you have tried and why a decision is needed.",
            )}
          />
        </label>
        <div className="intake-grid">
          <label className="field">
            <span>{t("Constraints")}</span>
            <textarea
              value={constraints}
              onChange={(event) => setConstraints(event.target.value)}
              rows={4}
              placeholder={t("One per line")}
            />
          </label>
          <label className="field">
            <span>{t("Stakeholders")}</span>
            <textarea
              value={stakeholders}
              onChange={(event) => setStakeholders(event.target.value)}
              rows={4}
              placeholder={t("One per line")}
            />
          </label>
        </div>
        <label className="field compact-field">
          <span>{t("Example")}</span>
          <span className="select-wrap">
            <select
              value={example}
              onChange={(event) => selectExample(event.target.value)}
            >
              <option value="">{t("Choose an example")}</option>
              {Object.entries(config.examples).map(([id, item]) => (
                <option key={id} value={id}>
                  {t(item.label)}
                </option>
              ))}
            </select>
            <ChevronDown size={15} />
          </span>
        </label>
        <p className="start-notice" id={noticeId}>
          {t(
            "Your input and intermediate results go to the OpenAI API and are stored in plain text in SQLite on this computer.",
          )}{" "}
          {webSearch
            ? t("Model calls and web searches incur charges.")
            : t("Model calls incur charges even with web search off.")}{" "}
          {t("Do not enter personal or confidential information.")}
        </p>
        <footer className="start-footer">
          <span>
            {t(config.profiles[profile]?.label ?? "")} /{" "}
            {webSearch ? t("Web search on") : t("Web search off")}
          </span>
          <button
            className="primary-button"
            disabled={busy || !question.trim() || !selectedModel}
            aria-describedby={noticeId}
            type="submit"
          >
            <Sparkles size={17} />
            {busy ? t("Starting…") : t("Start discussion")}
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
