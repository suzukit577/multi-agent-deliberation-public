"""Turn hosted search citations into validated evidence updates."""

from datetime import UTC, datetime
from urllib.parse import urlsplit, urlunsplit

from deliberation.ids import next_id
from settings import settings
from utils.markdown import markdown_link
from utils.output_guard import clean_text


def extract_response(
    response,
    existing: list[dict],
    research_pass: int,
    request_ids: list[str] | None = None,
) -> tuple[str, list[dict]]:
    """Convert Responses API message text and citations into Markdown and evidence updates."""
    text_parts: list[str] = []
    evidence: list[dict] = []
    active_ids = request_ids or []
    retrieved_at = datetime.now(UTC).isoformat()
    for item in response.output:
        if getattr(item, "type", "") != "message":
            continue
        for content in getattr(item, "content", []):
            if getattr(content, "type", "") != "output_text":
                continue
            text_parts.append(_annotated_text(content, existing, evidence, research_pass, active_ids, retrieved_at))
    return "\n".join(text_parts).strip(), evidence


def _annotated_text(
    content,
    existing: list[dict],
    evidence: list[dict],
    research_pass: int,
    request_ids: list[str],
    retrieved_at: str,
) -> str:
    """Format citations in one output_text block as Markdown and append evidence updates."""
    text = str(content.text)
    replacements: list[tuple[int, int, str]] = []
    for annotation in content.annotations:
        if getattr(annotation, "type", "") != "url_citation":
            continue
        url = _canonical_url(str(annotation.url))
        if not url:
            continue
        title = clean_text(annotation.title or url, settings.max_record_item_chars)
        replacements.append((annotation.start_index, annotation.end_index, markdown_link(title, url)))
        question_ids = _request_ids_near(text, annotation.start_index, request_ids)
        if _update_existing_evidence(existing, evidence, url, question_ids):
            continue
        if len(evidence) >= settings.max_evidence_per_pass:
            continue
        evidence.append({
            "id": next_id("E", (item.get("id") for item in [*existing, *evidence])),
            "title": title,
            "url": url,
            "claim": _claim_near(text, annotation.start_index),
            "research_pass": research_pass,
            "research_question_ids": question_ids,
            "source_domain": urlsplit(url).hostname or "",
            "retrieved_at": retrieved_at,
        })
    # Annotation indexes refer to the original text. Work backwards to keep earlier offsets intact.
    for start, end, replacement in sorted(replacements, reverse=True):
        text = text[:start] + replacement + text[end:]
    return text


def _update_existing_evidence(existing: list[dict], updates: list[dict], url: str, question_ids: list[str]) -> bool:
    """For known URLs, add only new research request links to the existing evidence."""
    for index, item in enumerate(updates):
        if _canonical_url(str(item.get("url", ""))) == url:
            updates[index] = _with_question_ids(item, question_ids)
            return True
    for item in existing:
        if _canonical_url(str(item.get("url", ""))) == url:
            updates.append(_with_question_ids(item, question_ids))
            return True
    return False


def _with_question_ids(item: dict, question_ids: list[str]) -> dict:
    """Return a copy with unique research request references and leave the original evidence intact."""
    return {
        **item,
        "research_question_ids": list(dict.fromkeys([*item.get("research_question_ids", []), *question_ids])),
    }


def _canonical_url(url: str) -> str:
    """Normalize safe HTTP(S) citations and return an empty string for other inputs."""
    candidate = url.strip()
    if len(candidate) > 2048 or any(ord(character) < 32 or ord(character) == 127 for character in candidate):
        return ""
    try:
        parts = urlsplit(candidate)
        hostname = parts.hostname
        # Accessing the port property raises ValueError for nonnumeric and out-of-range ports.
        _ = parts.port
    except ValueError:
        return ""
    if parts.scheme.lower() not in {"http", "https"} or not hostname or parts.username or parts.password:
        return ""
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path, parts.query, ""))


def _claim_near(text: str, start: int) -> str:
    """Extract the sentence around a citation as the claim associated with its evidence."""
    left = max(text.rfind("。", 0, start), text.rfind("\n", 0, start)) + 1
    candidates = [index for index in (text.find("。", start), text.find("\n", start)) if index >= 0]
    right = min(candidates) + 1 if candidates else min(len(text), start + 220)
    return text[left:right].strip()[: settings.max_record_item_chars]


def _request_ids_near(text: str, citation_start: int, request_ids: list[str]) -> list[str]:
    """Return the last research request marker preceding the citation."""
    positions = {
        request_id: max(
            text.rfind(f"[{request_id}]", 0, citation_start + 1),
            text.rfind(f"{request_id}:", 0, citation_start + 1),
        )
        for request_id in request_ids
    }
    latest = max(positions.values(), default=-1)
    if latest >= 0:
        return [request_id for request_id, position in positions.items() if position == latest]
    return request_ids if len(request_ids) == 1 else []
