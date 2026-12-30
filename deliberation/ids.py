"""Define shared rules for prefixed sequential IDs in deliberation state."""

from collections.abc import Iterable


def id_number(prefix: str, value: object) -> int | None:
    """Parse the sequence number following the prefix or return None for an invalid ID."""
    text = str(value or "")
    suffix = text[len(prefix) :] if text.startswith(prefix) else ""
    return int(suffix) if suffix.isdigit() else None


def next_id(prefix: str, values: Iterable[object]) -> str:
    """Return the next prefixed ID that does not collide with existing values."""
    numbers = [number for value in values if (number := id_number(prefix, value)) is not None]
    return f"{prefix}{max(numbers, default=0) + 1}"


def id_sort_key(prefix: str, value: object) -> tuple[bool, int]:
    """Sort valid IDs by sequence and stably move malformed values to the end."""
    number = id_number(prefix, value)
    return number is None, number or 0
