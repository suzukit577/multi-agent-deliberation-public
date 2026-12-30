"""Run single-pass generation and the deliberation graph on preregistered inputs and verify output references."""

from typing import cast

from langchain_core.runnables import RunnableConfig
from langgraph.types import Command
from pydantic import BaseModel, ConfigDict

from agents.common import invoke_structured
from agents.decision_editor import DecisionRecordOutput, _normalize_record
from deliberation.state import AgentState, build_initial_state
from deliberation.workflow import build_graph
from evaluation.fixed_inputs import MODEL
from evaluation.fixed_provider import Meter, StopRun
from evaluation.trace_quality import evaluate_trace
from settings import settings
from utils.output_guard import clean_text


class Option(BaseModel):
    """Option shown to reviewers of both methods."""

    model_config = ConfigDict(json_schema_extra={"description": "両方式の評価者に提示する選択肢"})

    id: str
    name: str
    summary: str


class SingleOutput(BaseModel):
    """Collect the options and final record in one generation for the single-pass method."""

    model_config = ConfigDict(json_schema_extra={"description": "単独方式では一度の生成で選択肢と最終記録を受け取る"})

    options: list[Option]
    record: DecisionRecordOutput


def initial(case: dict, profile: str = "standard") -> AgentState:
    """Load the requested profile, disable external research and register fixed sources."""
    title, _, body = case["original"].partition("\n")
    state = build_initial_state(
        title, body, run_profile=profile, model=MODEL, reasoning_effort="low", web_search_enabled=False
    )
    state["evidence"] = [dict(source, kind="fixture", case_id=case["case_id"]) for source in case["sources"]]
    return state


def single(state: AgentState, meter: Meter) -> AgentState:
    """Compare, challenge and decide in one call with the same output cap as the standard record."""
    model = meter.factory(MODEL, 0.2, settings.decision_editor_max_output_tokens, "low")
    result, _ = invoke_structured(
        model,
        SingleOutput,
        "意思決定者のために日本語で選択肢を比較し、反証を検討して意思決定記録を作る。架空の対話や他者の発言は作らない。",
        "2〜4案をO1から順に採番する。全選択肢の採否理由と全判断基準に対する評価を記録する。事実にはE1〜E3を引用する。",
    )
    if result is None:
        meter.flags.add("fallback")
        return state
    state["options"] = [
        dict(
            id=clean_text(o.id, 50),
            name=clean_text(o.name, 100),
            summary=clean_text(o.summary, settings.max_deliberation_chars),
        )
        for o in result.options[: settings.max_options]
    ]
    state["final_report"] = _normalize_record(result.record, state)
    return state


def deliberate(state: AgentState, meter: Meter) -> AgentState:
    """Advance the graph one node at a time and approve both checkpoints without edits."""
    graph = build_graph(model_factory=meter.factory)
    config: RunnableConfig = {"configurable": {"thread_id": "comparison"}}
    request = state
    while True:
        graph.invoke(request, config)
        snapshot = graph.get_state(config)
        state = cast(AgentState, snapshot.values)
        if not snapshot.next:
            return state
        node = snapshot.next[0]
        # Supply an answer only at a checkpoint. Resume a pause before a node without input.
        if node == "brief_review":
            request = Command(resume=state["brief"])
        elif node == "decision_review":
            request = Command(resume={"action": "accept"})
        elif node == "researcher":
            raise ValueError("Unexpected research request")
        else:
            request = None
            try:
                count = state["reviewer_count"] if node == "review_panel" else 1
                if state["run_profile"] == "focused" and node != "decision_editor":
                    cap = {
                        "strategist": settings.strategist_max_output_tokens,
                        "review_panel": settings.reviewer_max_output_tokens,
                        "challenger": settings.challenger_max_output_tokens,
                        "strategist_response": settings.strategist_max_output_tokens,
                        "facilitator_synthesis": settings.synthesis_max_output_tokens,
                    }[node]
                    meter.check_intermediate(count, cap)
                else:
                    meter.check(count)
            except StopRun:
                return state
        if state.get("strategy", {}).get("status") == "fallback":
            meter.flags.add("fallback")


def inspect_record(state: AgentState, raw: dict | None, case: dict, panel: bool) -> dict:
    """Check references removed during normalization and separate turn-specific checks from shared ones."""
    record = state.get("final_report") or {}
    options = state["options"]
    ids = {o["id"] for o in options}
    sources = {s["id"] for s in case["sources"]}
    submitted = raw or {}
    cited = submitted.get("supporting_evidence_ids", [])
    dispositions = submitted.get("options_considered", [])
    criteria = set(case["decision_criteria"])
    checked = {x["criterion"] for x in record.get("criteria_assessment", []) if x["assessment"].strip()}
    common = {
        "options": 2 <= len(options) <= settings.max_options
        and len(ids) == len(options)
        and all(o["id"] and o["name"] and o["summary"] for o in options),
        "recommendation": bool(submitted.get("recommended_option_id")) and submitted["recommended_option_id"] in ids,
        "dispositions": len(dispositions) == len(ids)
        and bool(ids)
        and {x["option_id"] for x in dispositions if x["reason"].strip() and x["disposition"].strip()} == ids,
        "sources": bool(cited) and set(cited) <= sources,
        "criteria": criteria <= checked,
        "fields": all(
            record.get(key)
            for key in (
                "title",
                "recommendation",
                "rationale",
                "executive_summary",
                "dissenting_views",
                "assumptions_and_risks",
                "remaining_questions",
                "action_items",
            )
        )
        and all(all(item.get(k) for k in ("action", "owner", "timing")) for item in record.get("action_items", [])),
    }
    trace = {}
    if panel:
        turns = state["deliberation_turns"]
        trace = {
            item["name"]: item["passed"]
            for item in evaluate_trace(dict(state))["checks"]
            if turns and item["name"] in ("reference_integrity", "reply_integrity", "feedback_coverage")
        }
        trace.update(
            turns=bool(turns),
            reviews=bool(state["evaluations"]) and not record.get("missing_review_perspective_ids"),
            criteria=criteria <= set(state["brief"].get("decision_criteria", [])),
            research_retained={q["id"] for q in state["research_backlog"] if q["status"] in {"pending", "unresolved"}}
            == set(record.get("unresolved_research_request_ids", [])),
            issues_retained={i["id"] for i in state["issue_ledger"] if i["status"] == "open"}
            == set(record.get("open_issue_ids", [])),
            warnings_retained=record.get("warnings") == state["research_warnings"],
        )
    return dict(
        common=common,
        trace=trace,
        unresolved_research=len(record.get("unresolved_research_request_ids", [])),
        missing_criteria=sorted(criteria - checked),
        invalid_sources=sorted(set(cited) - sources),
    )
