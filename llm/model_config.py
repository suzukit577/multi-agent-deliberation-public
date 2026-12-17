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
        label="バランス",
        description="高い推論品質とコストのバランスを重視する既定候補です。",
    ),
    "gpt-6-luna": OpenAIModelPreset(
        label="速度・コスト優先",
        description="焦点を絞った大量処理向けの効率的な候補です。",
    ),
    "gpt-5.6-terra": OpenAIModelPreset(
        label="互換・コスト重視",
        description="GPT-5.6世代で品質とコストを両立する候補です。",
    ),
    "gpt-6-astra": OpenAIModelPreset(
        label="最高品質",
        description="複雑な調査・比較向けです。応答時間とAPI利用料を確認してください。",
    ),
}
OPENAI_CUSTOM_MODEL = "__custom__"
OPENAI_REASONING_OPTIONS = {"none": "速度優先", "low": "バランス", "medium": "品質優先"}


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
