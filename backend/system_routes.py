"""Serve health checks and the runtime settings for the start screen."""

from fastapi import APIRouter

from backend.view_models import RuntimeConfigView
from deliberation.config import RUN_PROFILES, normalize_run_profile
from deliberation.roles import PERSPECTIVES
from llm.model_config import OPENAI_MODEL_PRESETS, OPENAI_REASONING_OPTIONS, normalize_reasoning_effort
from settings import settings
from utils.examples import load_examples

router = APIRouter(prefix="/api/v1", tags=["system"])


@router.get("/health")
def health() -> dict[str, str]:
    """Indicate that the process can serve HTTP requests."""
    return {"status": "ok"}


@router.get("/config", response_model=RuntimeConfigView)
def runtime_config() -> RuntimeConfigView:
    """Return the options, limits and examples used on the start screen."""
    # Normalize defaults as at runtime to keep unknown environment values out of the browser.
    default_profile = normalize_run_profile(settings.default_run_profile)
    return RuntimeConfigView.model_validate({
        "defaults": {
            "profile": default_profile,
            "reasoning_effort": normalize_reasoning_effort(settings.openai_reasoning_effort),
            "model": settings.openai_model,
        },
        "profiles": {
            name: {
                "label": item.label,
                "description": item.description,
                "reviewer_count": item.reviewer_count,
                "min_deliberation_cycles": item.min_deliberation_cycles,
                "max_deliberation_cycles": item.max_deliberation_cycles,
                "max_research_passes": item.max_research_passes,
                "max_human_continuations": item.max_human_continuations,
            }
            for name, item in RUN_PROFILES.items()
        },
        "openai_models": {
            name: {
                "label": item.label,
                "description": item.description,
            }
            for name, item in OPENAI_MODEL_PRESETS.items()
        },
        "reasoning_options": OPENAI_REASONING_OPTIONS,
        "perspectives": {key: {"label": item.label, "mandate": item.mandate} for key, item in PERSPECTIVES.items()},
        "examples": {key: {"label": label, "theme": theme} for key, (label, theme) in load_examples().items()},
        "limits": {
            "question": settings.max_question_length,
            "context": settings.max_context_length,
            "feedback": settings.max_feedback_length,
        },
    })
