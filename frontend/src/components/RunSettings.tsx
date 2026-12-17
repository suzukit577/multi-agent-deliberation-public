import { ChevronDown, Cpu, Search, SlidersHorizontal } from "lucide-react";

import type { RuntimeConfig } from "../domain/runtime";

export const CUSTOM_MODEL = "__custom__";

interface RunSettingsProps {
  config: RuntimeConfig;
  profile: string;
  onProfileChange: (value: string) => void;
  reasoning: string;
  onReasoningChange: (value: string) => void;
  modelChoice: string;
  onModelChoiceChange: (value: string) => void;
  customModel: string;
  onCustomModelChange: (value: string) => void;
  webSearch: boolean;
  onWebSearchChange: (value: boolean) => void;
}

/** 実行予算、OpenAIモデル、Web検索を開始前に確定する設定パネル */
export function RunSettings({
  config,
  profile,
  onProfileChange,
  reasoning,
  onReasoningChange,
  modelChoice,
  onModelChoiceChange,
  customModel,
  onCustomModelChange,
  webSearch,
  onWebSearchChange,
}: RunSettingsProps) {
  const modelOptions = Object.entries(config.openai_models).map(
    ([id, value]) => ({ id, label: `${value.label} / ${id}` }),
  );

  return (
    <aside className="run-settings" aria-label="Run settings">
      <div className="section-heading settings-heading">
        <div>
          <span className="eyebrow">Settings</span>
          <h2>Run settings</h2>
        </div>
        <SlidersHorizontal size={18} />
      </div>
      <label className="toggle-row">
        <span>
          <Search size={16} />
          <span>
            <strong>Web search</strong>
            <small>Find current information and sources to cite</small>
          </span>
        </span>
        <input
          type="checkbox"
          checked={webSearch}
          onChange={(event) => onWebSearchChange(event.target.checked)}
        />
      </label>
      <label className="field">
        <span>Mode</span>
        <span className="select-wrap">
          <select
            value={profile}
            onChange={(event) => onProfileChange(event.target.value)}
          >
            {Object.entries(config.profiles).map(([id, item]) => (
              <option key={id} value={id}>
                {item.label}
              </option>
            ))}
          </select>
          <ChevronDown size={15} />
        </span>
        <small>{config.profiles[profile]?.description}</small>
      </label>
      <label className="field">
        <span>OpenAI model</span>
        <span className="select-wrap">
          <select
            value={modelChoice}
            onChange={(event) => onModelChoiceChange(event.target.value)}
          >
            {modelOptions.map((option) => (
              <option key={option.id} value={option.id}>
                {option.label}
              </option>
            ))}
            <option value={CUSTOM_MODEL}>Custom model ID</option>
          </select>
          <ChevronDown size={15} />
        </span>
      </label>
      {modelChoice === CUSTOM_MODEL && (
        <label className="field">
          <span>Model ID</span>
          <input
            value={customModel}
            onChange={(event) => onCustomModelChange(event.target.value)}
            required
          />
        </label>
      )}
      <fieldset className="field-group">
        <legend>Reasoning effort</legend>
        <div className="segmented-control three-options">
          {Object.entries(config.reasoning_options).map(([id, label]) => (
            <button
              className={reasoning === id ? "selected" : ""}
              key={id}
              onClick={() => onReasoningChange(id)}
              type="button"
            >
              <Cpu size={14} />
              {label}
            </button>
          ))}
        </div>
      </fieldset>
    </aside>
  );
}
