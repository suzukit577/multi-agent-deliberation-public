"""v2熟議のメトリクス集約とDecision Record成果物出力を扱う"""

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
_ISSUE_STATUS_LABELS = {"open": "未解決", "resolved": "解決", "accepted_risk": "リスク受容"}


def summarize_metrics(agent_metrics: dict[str, list[dict]]) -> dict:
    """role別メトリクスを合算し、実行全体とrole別の集計を返す"""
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
    """空でない文字列リストをMarkdown sectionとして追加する"""
    if not values:
        return
    lines.extend([f"### {title}", "", *(f"- {markdown_text(item)}" for item in values), ""])


def build_markdown_report(state: Mapping[str, Any], messages: list[dict]) -> str:
    """構造化stateから出典付きDecision Record Markdownを生成する"""
    lines = [
        "# Decision Record",
        "",
        "## 実行情報",
        "",
        f"- モデル: {markdown_text(state.get('model', ''))}",
        f"- 推論強度: {markdown_text(state.get('reasoning_effort', ''))}",
        f"- 実行モード: {markdown_text(state.get('run_profile', ''))}",
        f"- Web検索: {'有効' if state.get('web_search_enabled') else '無効'}",
        "",
        "## 決めたいこと",
        "",
        markdown_text(state.get("question", "")),
    ]
    if context := state.get("context"):
        lines.extend(["", "## 背景", "", markdown_text(context)])

    brief = state.get("brief") or {}
    lines.extend(["", "## Decision Brief", ""])
    for key, label in (
        ("decision_statement", "意思決定"),
        ("scope", "範囲"),
        ("desired_output", "成果物"),
        ("success_state", "成功状態"),
    ):
        if value := brief.get(key):
            lines.append(f"- {label}: {markdown_text(value)}")
    for key, label in (
        ("decision_criteria", "判断基準"),
        ("constraints", "制約"),
        ("research_questions", "調査質問"),
        ("selected_perspectives", "専門視点"),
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
                lines.append(f"  - 理由: {markdown_text(reason)}")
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
            _append_list(lines, "利点", item.get("advantages", []))
            _append_list(lines, "欠点", item.get("drawbacks", []))
            _append_list(lines, "成立条件", item.get("conditions", []))

    issues = state.get("issue_ledger") or []
    if issues:
        lines.extend(["", "## Issue Ledger", ""])
        for item in issues:
            status = _ISSUE_STATUS_LABELS.get(str(item.get("status")), str(item.get("status", "")))
            criterion = item.get("criterion", "未分類")
            lines.append(
                f"- [{markdown_text(item.get('id'))}] **{markdown_text(status)} / "
                f"{markdown_text(item.get('priority', ''))}** ({markdown_text(criterion)}): "
                f"{markdown_text(item.get('issue', ''))}"
            )
            if resolution := item.get("resolution"):
                lines.append(f"  - 対応: {markdown_text(resolution)}")

    audit = state.get("issue_audit") or {}
    if coverage := audit.get("criterion_coverage"):
        lines.extend(["", "## Issue Design Check", ""])
        lines.append(f"- 監査状態: {markdown_text(audit.get('status', 'needs_review'))}")
        for item in coverage:
            linked = ", ".join(markdown_text(value) for value in item.get("issue_ids", [])) or "なし"
            lines.append(
                f"- {markdown_text(item.get('criterion', ''))}: {markdown_text(item.get('status', ''))} "
                f"(関連論点: {linked}) — {markdown_text(item.get('assessment', ''))}"
            )
        _append_list(lines, "重複の可能性", audit.get("overlap_warnings", []))
        _append_list(lines, "記述の曖昧さ", audit.get("clarity_warnings", []))

    report = state.get("final_report") or {}
    lines.extend(["", "## Final Decision", ""])
    if recommendation := report.get("recommendation"):
        lines.extend(["### 推奨", "", markdown_text(recommendation), ""])
    if rationale := report.get("rationale"):
        lines.extend(["### 判断根拠", "", markdown_text(rationale), ""])
    _append_list(lines, "異論", report.get("dissenting_views", []))
    _append_list(lines, "前提・リスク", report.get("assumptions_and_risks", []))
    _append_list(lines, "残課題", report.get("remaining_questions", []))
    _append_list(lines, "未解決論点ID", report.get("open_issue_ids", []))
    _append_list(lines, "未完了調査ID", report.get("unresolved_research_request_ids", []))
    _append_list(lines, "実行時の警告", report.get("warnings", []))
    _append_list(lines, "未取得レビュー視点", report.get("missing_review_perspective_ids", []))
    actions = report.get("action_items") or []
    if actions:
        lines.extend(["### 次アクション", ""])
        for index, item in enumerate(actions, 1):
            lines.append(
                f"{index}. {markdown_text(item.get('action', ''))}（担当: "
                f"{markdown_text(item.get('owner', ''))} / 時期: {markdown_text(item.get('timing', ''))}）"
            )
    return "\n".join(lines).strip() + "\n"


def build_trace_json(state: Mapping[str, Any], messages: list[dict], interventions: list[dict]) -> str:
    """再現・分析用のstate、prompt履歴、Human Checkpoint入力をJSON化する"""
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
