"""Build application settings from environment variables and fixed values."""

import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

_ROOT = Path(__file__).resolve().parent


def _environment_flag(name: str, default: bool = False) -> bool:
    """Interpret common boolean strings from the environment."""
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _database_path() -> Path:
    """Resolve relative SQLite paths from the repository root."""
    configured = Path(os.getenv("APP_DB_PATH", ".data/multi-agent-deliberation.sqlite3")).expanduser()
    # Anchor storage to one location to avoid separate databases for different working directories.
    return configured if configured.is_absolute() else (_ROOT / configured).resolve()


class Settings(BaseModel):
    """Limits for OpenAI, the deliberation workflow and structured output."""

    # OpenAI API connection and generation settings
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-6.1-sol").strip() or "gpt-6.1-sol"
    openai_timeout: float = 180.0  # Allow time for web search when setting the HTTP timeout.
    openai_max_retries: int = 2  # Let the SDK retry transient network and rate limit failures.
    openai_store_responses: bool = _environment_flag("OPENAI_STORE_RESPONSES")
    openai_reasoning_effort: str = os.getenv("OPENAI_REASONING_EFFORT", "low").strip().lower() or "low"
    openai_verbosity: str = os.getenv("OPENAI_VERBOSITY", "medium").strip().lower() or "medium"

    # Store the browser view and LangGraph checkpoints in one local database.
    database_path: Path = _database_path()

    # Intake and Human Checkpoints
    max_question_length: int = 1000
    max_context_length: int = 12000
    max_input_items: int = 8
    max_input_item_chars: int = 180
    max_feedback_length: int = 2000
    default_run_profile: str = "standard"

    # Decision Brief structure and limits
    facilitator_max_output_tokens: int = 2200
    max_brief_chars: int = 300
    max_brief_items: int = 6
    max_brief_item_chars: int = 180

    # Research and evidence limits
    researcher_max_output_tokens: int = 3200
    max_search_tool_calls: int = 3
    max_evidence_per_pass: int = 8
    max_evidence_total: int = 12
    max_research_requests: int = 24
    max_research_requests_per_pass: int = 4
    max_new_research_requests_per_cycle: int = 3

    # Limits on option comparisons and deliberation content
    # Responses API output includes reasoning tokens. Leave room for complete option and issue lists in JSON.
    strategist_max_output_tokens: int = 5200
    reviewer_max_output_tokens: int = 2400
    challenger_max_output_tokens: int = 3000
    synthesis_max_output_tokens: int = 4400
    max_options: int = 4
    max_option_items: int = 5
    max_evaluations: int = 3
    max_deliberation_chars: int = 720
    max_initial_issues: int = 3
    max_new_issues_per_cycle: int = 1
    max_tracked_issues: int = 6

    # Limits on the final Decision Record
    decision_editor_max_output_tokens: int = 4800
    max_record_items: int = 8
    max_record_item_chars: int = 420


settings = Settings()
