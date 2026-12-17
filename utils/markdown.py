"""未信頼値をMarkdown本文または安全なlinkへ変換する"""

import re

_MARKDOWN_PUNCTUATION = re.compile(r"([\\`*_{}\[\]<>()#+\-.!|])")


def markdown_text(value: object) -> str:
    """未信頼文字列をMarkdown構文として解釈されない本文へescapeする"""
    return _MARKDOWN_PUNCTUATION.sub(r"\\\1", str(value or ""))


def markdown_link(text: object, target: object) -> str:
    """link textとtargetがMarkdown構文を終了しない形へescapeして返す"""
    safe_text = markdown_text(text)
    safe_target = str(target or "").replace("\\", "%5C").replace("(", "%28").replace(")", "%29")
    return f"[{safe_text}]({safe_target})"
