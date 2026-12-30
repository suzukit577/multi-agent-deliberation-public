"""Validate the preregistered Japanese questions and fictional sources and preserve their order for both methods."""

import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
MATERIAL_DIGEST = "2048f2a00e8eaf0abcf5f994ffbf25efc448a64b97d39a7610840094b9a4e0b7"
MODEL = "gpt-6.1-sol"
SINGLE = "single"
PANEL = "deliberation-standard"
FOCUSED = "deliberation-focused"
PANELS = {"standard": PANEL, "focused": FOCUSED}


def digest(data: bytes) -> str:
    """Check input bytes against the run record."""
    return hashlib.sha256(data).hexdigest()


def load_cases(base: Path = BASE) -> list[dict]:
    """Accept only the source text specified by the comparison plan, excluding translated examples."""
    data = (base / "baseline-materials.json").read_bytes()
    if digest(data) != MATERIAL_DIGEST:
        raise ValueError("Changed source bundle")
    cases = json.loads(data)["cases"]
    for case in cases:
        original = (base / "inputs" / Path(case["example_file"]).name).read_bytes()
        if digest(original) != case["input_sha256"]:
            raise ValueError("Changed evaluation question")
        case["original"] = original.decode()
    return cases


def fixed_text(case: dict) -> str:
    """Preserve line breaks, document order and constraints. Never add retrieval times or URLs to the sources."""
    parts = [case["original"], "判断基準", *case["decision_criteria"]]
    for doc in case["sources"]:
        parts.extend([doc["id"], doc["title"], doc["text"], doc["limitations"]])
    return "\n".join(parts)


def schedule(cases: list[dict], profile: str = "standard") -> list[tuple[dict, int, str]]:
    """Repeat each case three times and alternate the first method by the parity of the case and run numbers."""
    panel = PANELS[profile]
    return [
        (case, repeat, mode)
        for i, case in enumerate(cases, 1)
        for repeat in (1, 2, 3)
        for mode in ((SINGLE, panel) if (i + repeat) % 2 == 0 else (panel, SINGLE))
    ]
