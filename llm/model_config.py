"""Define OpenAI model options and reasoning effort normalization."""

from dataclasses import dataclass
from typing import Literal

type ReasoningEffort = Literal["none", "low", "medium"]


@dataclass(frozen=True, slots=True)
class OpenAIModelPreset:
    """Display name and intended use of an OpenAI model option."""

    label: str
    description: str


# Accept custom model IDs but show only known options with comparable use cases at startup.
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
    """Normalize reasoning effort from the UI or environment to a supported setting."""
    normalized = (value or "low").strip().lower()
    if normalized == "none":
        return "none"
    if normalized == "medium":
        return "medium"
    return "low"


def reasoning_effort_for_model(model: str, value: str | None) -> ReasoningEffort:
    """Adjust reasoning effort to the selected model's supported range."""
    effort = normalize_reasoning_effort(value)
    # Map none to low for the configured GPT-6 Astra and Sol models.
    no_none_models = ("gpt-6-astra", "gpt-6.1-sol")
    return "low" if model.startswith(no_none_models) and effort == "none" else effort
