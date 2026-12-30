"""Normalize structured model output before saving it to state or displaying it."""

import re
import unicodedata
from collections.abc import Iterable

_UNSAFE_FORMAT_CHARACTERS = re.compile("[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]")
_CONTROL_CHARACTERS = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize_text(value: object) -> str:
    """Normalize Unicode and remove invisible characters that can disrupt display order or exports."""
    text = unicodedata.normalize("NFKC", str(value))
    return _UNSAFE_FORMAT_CHARACTERS.sub("", _CONTROL_CHARACTERS.sub("", text))


def clean_text(value: object, max_chars: int) -> str:
    """Normalize a value to one line within a character limit."""
    if value is None or max_chars <= 0:
        return ""
    # Strip bidirectional overrides and invisible control characters before saving to protect display order and artifacts.
    text = _sanitize_text(value)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_chars].rstrip()


def clean_multiline_text(value: object, max_chars: int) -> str:
    """Normalize text within a character limit while retaining paragraph breaks."""
    if value is None or max_chars <= 0:
        return ""
    text = _sanitize_text(value).replace("\r\n", "\n").replace("\r", "\n")
    # Collapse inline spaces only because paragraphs separate ideas in long background text.
    text = re.sub(r"[^\S\n]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text[:max_chars].rstrip()


def summarize_text(value: object, max_chars: int) -> str:
    """Shorten display text at a sentence boundary and append an ellipsis when content is omitted."""
    text = clean_text(value, max(max_chars * 4, max_chars + 1))
    if len(text) <= max_chars:
        return text
    if max_chars <= 1:
        return "…"[:max_chars]

    clipped = text[: max_chars - 1].rstrip()
    # Prefer sentence boundaries unless too little text would remain. Mark incomplete turns clearly.
    boundaries = [clipped.rfind(mark) for mark in ("。", "！", "？", ".", "!", "?")]
    boundary = max(boundaries, default=-1)
    if boundary >= max_chars // 2:
        clipped = clipped[: boundary + 1].rstrip()
    return f"{clipped}…"


def clean_items(values: Iterable[object] | None, max_items: int, max_chars: int) -> list[str]:
    """Drop empty and duplicate items and enforce item and character limits."""
    if values is None or max_items <= 0:
        return []
    source = [values] if isinstance(values, str) else values
    result: list[str] = []
    seen: set[str] = set()
    for value in source:
        text = clean_text(value, max_chars)
        # Strip Markdown and list prefixes from structured fields because the UI adds its own markers.
        text = re.sub(r"^(?:[-*・•]\s*|\d+[.)]\s+)", "", text)
        key = re.sub(r"\W+", "", text).casefold()
        if not text or not key or key in seen:
            continue
        seen.add(key)
        result.append(text)
        if len(result) >= max_items:
            break
    return result


def split_items(value: object, max_items: int, max_chars: int) -> list[str]:
    """Split text at slashes or line breaks and limit the result."""
    text = unicodedata.normalize("NFKC", str(value or "")).strip()
    if not text or text in {"なし", "[]"}:
        return []
    return clean_items(re.split(r"\s*(?:/|／|\n)\s*", text), max_items, max_chars)


def normalize_items(value: object, max_items: int, max_chars: int) -> list[str]:
    """Normalize structured arrays and delimited text from smaller models to the same list format."""
    if isinstance(value, str):
        return split_items(value, max_items, max_chars)
    if isinstance(value, Iterable) and not isinstance(value, (dict, bytes)):
        return clean_items(value, max_items, max_chars)
    return []
