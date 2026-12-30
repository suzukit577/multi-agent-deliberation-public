"""Convert untrusted values to Markdown text or safe links."""

import re

_MARKDOWN_PUNCTUATION = re.compile(r"([\\`*_{}\[\]<>()#+\-.!|])")


def markdown_text(value: object) -> str:
    """Escape untrusted text to prevent interpretation as Markdown."""
    return _MARKDOWN_PUNCTUATION.sub(r"\\\1", str(value or ""))


def markdown_link(text: object, target: object) -> str:
    """Escape link text and targets so they cannot close the enclosing Markdown syntax."""
    safe_text = markdown_text(text)
    safe_target = str(target or "").replace("\\", "%5C").replace("(", "%28").replace(")", "%29")
    return f"[{safe_text}]({safe_target})"
