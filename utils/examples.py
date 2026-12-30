"""Read demo topics shared by the UI and CLI."""

from functools import cache
from pathlib import Path


# Examples are static during a run. Avoid reading files on every API request.
@cache
def load_examples() -> dict[str, tuple[str, str]]:
    """Use the first line as the label and the remaining lines as the topic."""
    examples_dir = Path(__file__).resolve().parents[1] / "examples"
    result: dict[str, tuple[str, str]] = {}
    if not examples_dir.is_dir():
        return result
    for path in sorted(examples_dir.glob("*.txt")):
        content = path.read_text(encoding="utf-8").strip()
        if not content:
            continue
        lines = content.split("\n", 1)
        label = lines[0].strip()
        # Keep single-line examples selectable by using the line as both label and body.
        text = lines[1].strip() if len(lines) > 1 else label
        result[path.stem.removeprefix("theme_")] = (label, text)
    return result
