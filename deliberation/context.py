"""構造化stateをprompt向けの安定したJSONへ変換する"""

import json
from typing import Any

from deliberation.human_directives import human_directives_context
from deliberation.state import AgentState


def prompt_json(value: Any) -> str:
    """日本語をescapeせず、field順を維持した読みやすいJSONを返す"""
    return json.dumps(value, ensure_ascii=False, indent=2, default=str)


def evidence_ids(state: AgentState) -> set[str]:
    """stateに存在するEvidence IDだけを集合で返す"""
    return {str(item.get("id")) for item in state.get("evidence", []) if item.get("id")}


def option_ids(state: AgentState) -> set[str]:
    """stateに存在するOption IDだけを集合で返す"""
    return {str(item.get("id")) for item in state.get("options", []) if item.get("id")}


def human_directives_prompt_context(state: AgentState) -> str:
    """追加指示履歴を最新優先規則とともにprompt用JSONへ変換する"""
    context = human_directives_context(state)
    return prompt_json(context) if context else "なし"


def research_backlog_context(state: AgentState) -> str:
    """未確認要求を優先し、確認済みは直近分だけ残したprompt用JSONを返す"""
    backlog = [dict(item) for item in state.get("research_backlog", [])]
    # 調査履歴全体はstateに残すが、回答済み要求の再投入でprefillが増えないよう文脈だけを絞る
    active = [item for item in backlog if item.get("status") != "answered"][-6:]
    answered = [item for item in backlog if item.get("status") == "answered"][-2:]
    selected = active + answered
    return prompt_json(selected) if selected else "なし"
