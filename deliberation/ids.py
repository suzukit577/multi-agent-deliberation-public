"""熟議state内で使う接頭辞付き連番IDの共通規則を提供する"""

from collections.abc import Iterable


def id_number(prefix: str, value: object) -> int | None:
    """指定接頭辞に続く連番を返し、不正なIDではNoneを返す"""
    text = str(value or "")
    suffix = text[len(prefix) :] if text.startswith(prefix) else ""
    return int(suffix) if suffix.isdigit() else None


def next_id(prefix: str, values: Iterable[object]) -> str:
    """既存値と衝突しない次の接頭辞付き連番IDを返す"""
    numbers = [number for value in values if (number := id_number(prefix, value)) is not None]
    return f"{prefix}{max(numbers, default=0) + 1}"


def id_sort_key(prefix: str, value: object) -> tuple[bool, int]:
    """正しい連番IDを先に並べ、不正値を安定して末尾へ送る"""
    number = id_number(prefix, value)
    return number is None, number or 0
