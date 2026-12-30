import { useText } from "../language";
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

/** Choose the run budget, OpenAI model and web search settings before starting. */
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
  const t = useText();
  const modelOptions = Object.entries(config.openai_models).map(
    ([id, value]) => ({ id, label: `${t(value.label)} / ${id}` }),
  );

  return (
    <aside className="run-settings" aria-label={t("Run settings")}>
      <div className="section-heading settings-heading">
        <div>
          <span className="eyebrow">{t("Settings")}</span>
          <h2>{t("Run settings")}</h2>
        </div>
        <SlidersHorizontal size={18} />
      </div>
      <label className="toggle-row">
        <span>
          <Search size={16} />
          <span>
            <strong>{t("Web search")}</strong>
            <small>{t("Find current information and sources to cite")}</small>
          </span>
        </span>
        <input
          type="checkbox"
          checked={webSearch}
          onChange={(event) => onWebSearchChange(event.target.checked)}
        />
      </label>
      <label className="field">
        <span>{t("Mode")}</span>
        <span className="select-wrap">
          <select
            value={profile}
            onChange={(event) => onProfileChange(event.target.value)}
          >
            {Object.entries(config.profiles).map(([id, item]) => (
              <option key={id} value={id}>
                {t(item.label)}
              </option>
            ))}
          </select>
          <ChevronDown size={15} />
        </span>
        <small>{config.profiles[profile]?.description}</small>
      </label>
      <label className="field">
        <span>{t("OpenAI model")}</span>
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
            <option value={CUSTOM_MODEL}>{t("Custom model ID")}</option>
          </select>
          <ChevronDown size={15} />
        </span>
      </label>
      {modelChoice === CUSTOM_MODEL && (
        <label className="field">
          <span>{t("Model ID")}</span>
          <input
            value={customModel}
            onChange={(event) => onCustomModelChange(event.target.value)}
            required
          />
        </label>
      )}
      <fieldset className="field-group">
        <legend>{t("Reasoning effort")}</legend>
        <div className="segmented-control three-options">
          {Object.entries(config.reasoning_options).map(([id, label]) => (
            <button
              className={reasoning === id ? "selected" : ""}
              key={id}
              onClick={() => onReasoningChange(id)}
              type="button"
            >
              <Cpu size={14} />
              {t(label)}
            </button>
          ))}
        </div>
      </fieldset>
    </aside>
  );
}
