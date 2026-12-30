"""Aggregate v2 deliberation metrics and export Decision Record artifacts."""

import json
from collections.abc import Mapping
from typing import Any

from utils.markdown import markdown_link, markdown_text

_ROLE_ORDER = (
    "facilitator",
    "researcher",
    "strategist",
    "review_panel",
    "challenger",
    "decision_editor",
)
# Translate reserved audit values only in Markdown. Preserve JSON traces and user-defined criteria.
_ISSUE_CRITERION_LABELS = {"横断": "Cross-cutting", "未分類": "Unclassified"}
_ISSUE_STATUS_LABELS = {"open": "Open", "resolved": "Resolved", "accepted_risk": "Risk accepted"}


def summarize_metrics(agent_metrics: dict[str, list[dict]]) -> dict:
    """Return totals for each role and for the full run."""
    rows = []
    for role in _ROLE_ORDER:
        metrics = agent_metrics.get(role, [])
        if not metrics:
            continue
        eval_tokens = sum(int(item.get("eval_tokens", 0) or 0) for item in metrics)
        eval_ms = sum(float(item.get("eval_ms", 0.0) or 0.0) for item in metrics)
        rows.append({
            "role": role,
            "calls": sum(int(item.get("call_count", 1) or 1) for item in metrics),
            "prompt_tokens": sum(int(item.get("prompt_tokens", 0) or 0) for item in metrics),
            "cached_tokens": sum(int(item.get("cached_tokens", 0) or 0) for item in metrics),
            "eval_tokens": eval_tokens,
            "llm_ms": sum(float(item.get("llm_call_ms", 0.0) or 0.0) for item in metrics),
            "tokens_per_second": eval_tokens / (eval_ms / 1000) if eval_ms > 0 else 0.0,
            "structured_failures": sum(
                int(item.get("structured_failures", item.get("structured_ok") is False) or 0) for item in metrics
            ),
            "incomplete_outputs": sum(
                int(item.get("incomplete_outputs", bool(item.get("output_incomplete"))) or 0) for item in metrics
            ),
        })
    total_eval_tokens = sum(row["eval_tokens"] for row in rows)
    total_eval_ms = sum(
        float(item.get("eval_ms", 0.0) or 0.0) for metrics in agent_metrics.values() for item in metrics
    )
    slowest = max(rows, key=lambda row: row["llm_ms"], default=None)
    return {
        "calls": sum(row["calls"] for row in rows),
        "prompt_tokens": sum(row["prompt_tokens"] for row in rows),
        "cached_tokens": sum(row["cached_tokens"] for row in rows),
        "eval_tokens": total_eval_tokens,
        "llm_ms": sum(row["llm_ms"] for row in rows),
        "tokens_per_second": total_eval_tokens / (total_eval_ms / 1000) if total_eval_ms > 0 else 0.0,
        "structured_failures": sum(row["structured_failures"] for row in rows),
        "incomplete_outputs": sum(row["incomplete_outputs"] for row in rows),
        "slowest_role": slowest["role"] if slowest else "",
        "by_role": rows,
    }


def _append_list(lines: list[str], title: str, values: list[str]) -> None:
    """Append a list of nonempty strings as a Markdown section."""
    if not values:
        return
    lines.extend([f"### {title}", "", *(f"- {markdown_text(item)}" for item in values), ""])


def build_markdown_report(state: Mapping[str, Any], messages: list[dict]) -> str:
    """Render a Decision Record with citations from structured state."""
    lines = [
        "# Decision Record",
        "",
        "## Run settings",
        "",
        f"- Model: {markdown_text(state.get('model', ''))}",
        f"- Reasoning effort: {markdown_text(state.get('reasoning_effort', ''))}",
        f"- Profile: {markdown_text(state.get('run_profile', ''))}",
        f"- Web search: {'On' if state.get('web_search_enabled') else 'Off'}",
        "",
        "## Question",
        "",
        markdown_text(state.get("question", "")),
    ]
    if context := state.get("context"):
        lines.extend(["", "## Background", "", markdown_text(context)])

    brief = state.get("brief") or {}
    lines.extend(["", "## Decision Brief", ""])
    for key, label in (
        ("decision_statement", "Decision"),
        ("scope", "Scope"),
        ("desired_output", "Deliverables"),
        ("success_state", "Success criteria"),
    ):
        if value := brief.get(key):
            lines.append(f"- {label}: {markdown_text(value)}")
    for key, label in (
        ("decision_criteria", "Decision criteria"),
        ("constraints", "Constraints"),
        ("research_questions", "Research questions"),
        ("selected_perspectives", "Review perspectives"),
    ):
        if values := brief.get(key):
            lines.append(f"- {label}: {' / '.join(markdown_text(item) for item in values)}")

    research_backlog = state.get("research_backlog") or []
    if research_backlog:
        lines.extend(["", "## Research Backlog", ""])
        for item in research_backlog:
            lines.append(
                f"- [{markdown_text(item.get('id'))}] **{markdown_text(item.get('status'))} / "
                f"{markdown_text(item.get('priority'))}**: {markdown_text(item.get('question'))}"
            )
            if reason := item.get("reason"):
                lines.append(f"  - Reason: {markdown_text(reason)}")
            if evidence_ids := item.get("evidence_ids"):
                lines.append(f"  - Evidence: {', '.join(markdown_text(value) for value in evidence_ids)}")

    evidence = state.get("evidence") or []
    if evidence:
        lines.extend(["", "## Evidence", ""])
        for item in evidence:
            lines.append(
                f"- [{markdown_text(item.get('id'))}] {markdown_link(item.get('title'), item.get('url'))} — "
                f"{markdown_text(item.get('claim', ''))}"
            )

    options = state.get("options") or []
    if options:
        lines.extend(["", "## Options", ""])
        for item in options:
            lines.extend([
                f"### {markdown_text(item.get('id'))}: {markdown_text(item.get('name'))}",
                "",
                markdown_text(item.get("summary", "")),
                "",
            ])
            _append_list(lines, "Advantages", item.get("advantages", []))
            _append_list(lines, "Drawbacks", item.get("drawbacks", []))
            _append_list(lines, "Conditions", item.get("conditions", []))

    issues = state.get("issue_ledger") or []
    if issues:
        lines.extend(["", "## Issue Ledger", ""])
        for item in issues:
            status = _ISSUE_STATUS_LABELS.get(str(item.get("status")), str(item.get("status", "")))
            criterion = str(item.get("criterion", "Unclassified"))
            criterion = _ISSUE_CRITERION_LABELS.get(criterion, criterion)
            lines.append(
                f"- [{markdown_text(item.get('id'))}] **{markdown_text(status)} / "
                f"{markdown_text(item.get('priority', ''))}** ({markdown_text(criterion)}): "
                f"{markdown_text(item.get('issue', ''))}"
            )
            if resolution := item.get("resolution"):
                lines.append(f"  - Response: {markdown_text(resolution)}")

    audit = state.get("issue_audit") or {}
    if coverage := audit.get("criterion_coverage"):
        lines.extend(["", "## Issue Design Check", ""])
        lines.append(f"- Audit status: {markdown_text(audit.get('status', 'needs_review'))}")
        for item in coverage:
            linked = ", ".join(markdown_text(value) for value in item.get("issue_ids", [])) or "none"
            lines.append(
                f"- {markdown_text(item.get('criterion', ''))}: {markdown_text(item.get('status', ''))} "
                f"(Related issues: {linked}) — {markdown_text(item.get('assessment', ''))}"
            )
        _append_list(lines, "Possible overlap", audit.get("overlap_warnings", []))
        _append_list(lines, "Unclear wording", audit.get("clarity_warnings", []))

    report = state.get("final_report") or {}
    lines.extend(["", "## Final Decision", ""])
    if recommendation := report.get("recommendation"):
        lines.extend(["### Recommendation", "", markdown_text(recommendation), ""])
    if rationale := report.get("rationale"):
        lines.extend(["### Rationale", "", markdown_text(rationale), ""])
    _append_list(lines, "Dissenting views", report.get("dissenting_views", []))
    _append_list(lines, "Assumptions and risks", report.get("assumptions_and_risks", []))
    _append_list(lines, "Open questions", report.get("remaining_questions", []))
    _append_list(lines, "Open issue IDs", report.get("open_issue_ids", []))
    _append_list(lines, "Unfinished research request IDs", report.get("unresolved_research_request_ids", []))
    _append_list(lines, "Run warnings", report.get("warnings", []))
    _append_list(lines, "Missing review perspectives", report.get("missing_review_perspective_ids", []))
    actions = report.get("action_items") or []
    if actions:
        lines.extend(["### Next steps", ""])
        for index, item in enumerate(actions, 1):
            lines.append(
                f"{index}. {markdown_text(item.get('action', ''))} (Owner: "
                f"{markdown_text(item.get('owner', ''))} / Timing: {markdown_text(item.get('timing', ''))})"
            )
    return "\n".join(lines).strip() + "\n"


def build_trace_json(state: Mapping[str, Any], messages: list[dict], interventions: list[dict]) -> str:
    """Serialize state, prompt history and checkpoint input to JSON for reproduction and analysis."""
    payload = {
        "model": state.get("model", ""),
        "reasoning_effort": state.get("reasoning_effort", ""),
        "run_profile": state.get("run_profile", ""),
        "web_search_enabled": state.get("web_search_enabled", False),
        "state": state,
        "messages": messages,
        "interventions": interventions,
        "metrics_summary": summarize_metrics(state.get("agent_metrics", {})),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2, default=str)
