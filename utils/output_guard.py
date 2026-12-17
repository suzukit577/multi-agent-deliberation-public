"""LLM の structured output を UI / state に保存する前に正規化する"""

import re
import unicodedata
from collections.abc import Iterable

_UNSAFE_FORMAT_CHARACTERS = re.compile("[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]")
_CONTROL_CHARACTERS = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize_text(value: object) -> str:
    """Unicodeを正規化し、表示順や成果物を壊す不可視文字を除去する"""
    text = unicodedata.normalize("NFKC", str(value))
    return _UNSAFE_FORMAT_CHARACTERS.sub("", _CONTROL_CHARACTERS.sub("", text))


def clean_text(value: object, max_chars: int) -> str:
    """値を1行の文字列へ正規化し、指定文字数以内に収める"""
    if value is None or max_chars <= 0:
        return ""
    # 画面上の順序を偽装するbidi制御と、成果物を壊す不可視制御文字を保存前に除去する
    text = _sanitize_text(value)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_chars].rstrip()


def clean_multiline_text(value: object, max_chars: int) -> str:
    """段落境界を保ったまま文字列を正規化し、指定文字数以内に収める"""
    if value is None or max_chars <= 0:
        return ""
    text = _sanitize_text(value).replace("\r\n", "\n").replace("\r", "\n")
    # 長い背景情報では段落が意味の境界になるため、行内空白だけを縮約する
    text = re.sub(r"[^\S\n]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text[:max_chars].rstrip()


def summarize_text(value: object, max_chars: int) -> str:
    """表示用本文を文の境界で省略し、欠落がある場合は末尾へ省略記号を付ける"""
    text = clean_text(value, max(max_chars * 4, max_chars + 1))
    if len(text) <= max_chars:
        return text
    if max_chars <= 1:
        return "…"[:max_chars]

    clipped = text[: max_chars - 1].rstrip()
    # 極端に短くならない範囲で文末を優先し、発言が途中で正常終了したように見えるのを避ける
    boundaries = [clipped.rfind(mark) for mark in ("。", "！", "？", ".", "!", "?")]
    boundary = max(boundaries, default=-1)
    if boundary >= max_chars // 2:
        clipped = clipped[: boundary + 1].rstrip()
    return f"{clipped}…"


def clean_items(values: Iterable[object] | None, max_items: int, max_chars: int) -> list[str]:
    """空要素と重複を除き、項目数・文字数の上限を適用する"""
    if values is None or max_items <= 0:
        return []
    source = [values] if isinstance(values, str) else values
    result: list[str] = []
    seen: set[str] = set()
    for value in source:
        text = clean_text(value, max_chars)
        # structured field 内へ混入した Markdown/list 番号は UI 側で再付与するため除く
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
    """スラッシュまたは改行区切りの文字列を上限付きリストへ変換する"""
    text = unicodedata.normalize("NFKC", str(value or "")).strip()
    if not text or text in {"なし", "[]"}:
        return []
    return clean_items(re.split(r"\s*(?:/|／|\n)\s*", text), max_items, max_chars)


def normalize_items(value: object, max_items: int, max_chars: int) -> list[str]:
    """Structured outputの配列と小型モデル由来の区切り文字列を同じlistへ揃える"""
    if isinstance(value, str):
        return split_items(value, max_items, max_chars)
    if isinstance(value, Iterable) and not isinstance(value, (dict, bytes)):
        return clean_items(value, max_items, max_chars)
    return []
