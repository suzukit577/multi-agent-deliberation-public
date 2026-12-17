"""OpenAIモデル候補と推論強度の正規化規則を提供する"""

from dataclasses import dataclass
from typing import Literal

type ReasoningEffort = Literal["none", "low", "medium"]


@dataclass(frozen=True, slots=True)
class OpenAIModelPreset:
    """OpenAIモデル選択肢の表示名と想定用途"""

    label: str
    description: str


# 候補外のモデルIDも許可するが、用途を比較しやすい既知モデルだけを開始画面へ並べる
OPENAI_MODEL_PRESETS = {
    "gpt-6.1-sol": OpenAIModelPreset(
        label="Balanced",
        description="The default for balancing reasoning quality and cost.",
    ),
    "gpt-6-luna": OpenAIModelPreset(
        label="Speed and cost",
        description="For high volumes of focused tasks.",
    ),
    "gpt-5.6-terra": OpenAIModelPreset(
        label="Compatibility and cost",
        description="A GPT-5.6 option for balancing quality and cost.",
    ),
    "gpt-6-astra": OpenAIModelPreset(
        label="Quality",
        description="For complex research and comparisons. Check latency and API charges.",
    ),
}
OPENAI_CUSTOM_MODEL = "__custom__"
OPENAI_REASONING_OPTIONS = {"none": "Speed", "low": "Balanced", "medium": "Quality"}


def normalize_reasoning_effort(value: str | None) -> ReasoningEffort:
    """UI・環境変数由来の推論強度を対応値へ正規化する"""
    normalized = (value or "low").strip().lower()
    if normalized == "none":
        return "none"
    if normalized == "medium":
        return "medium"
    return "low"


def reasoning_effort_for_model(model: str, value: str | None) -> ReasoningEffort:
    """モデルが受理できるOpenAI推論強度へ補正する"""
    effort = normalize_reasoning_effort(value)
    # GPT-6 Astra/Sol系はnoneを受理しないため、UI共通値を最小のlowへ寄せる
    no_none_models = ("gpt-6-astra", "gpt-6.1-sol")
    return "low" if model.startswith(no_none_models) and effort == "none" else effort
