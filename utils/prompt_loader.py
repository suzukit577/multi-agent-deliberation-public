"""Load external prompt templates with a process-local cache."""

from functools import cache
from pathlib import Path

_PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


# Treat prompts as fixed during a run to avoid repeated reads across agents and sessions.
@cache
def load_prompt(name: str) -> str:
    """Read prompts/<name>.txt once and reuse the cached template for the same name."""
    return (_PROMPTS_DIR / f"{name}.txt").read_text(encoding="utf-8")
