"""Gather cited evidence through OpenAI Hosted Web Search."""

import logging
import time

from openai.types.shared_params import Reasoning

from agents.research_citations import extract_response as _extract_response
from deliberation.context import human_directives_prompt_context, prompt_json
from deliberation.research_backlog import pending_research_requests
from deliberation.state import AgentState
from llm.openai_client import get_responses_client
from llm.provider_errors import raise_for_fatal_provider_error
from settings import settings
from utils.llm_metrics import extract_responses_metrics, failed_metrics
from utils.prompt_loader import load_prompt

logger = logging.getLogger(__name__)


def build_researcher_input_prompt(state: AgentState) -> dict[str, str]:
    """Return the Researcher input shared by the UI and the Responses API call."""
    requests = pending_research_requests(state)
    return {
        "system": load_prompt("researcher_instructions"),
        "user": load_prompt("researcher_user").format(
            brief=prompt_json(state["brief"]),
            research_requests=prompt_json(requests),
            feedback=human_directives_prompt_context(state),
            existing_urls="\n".join(item["url"] for item in state["evidence"]) or "なし",
            research_pass=state["research_passes"] + 1,
            max_research_passes=state["max_research_passes"],
        ),
    }


def run_researcher(state: AgentState) -> tuple[str, list[dict], list[str], dict]:
    """Search pending requests and return a summary, evidence updates, warnings and metrics."""
    if not state["web_search_enabled"]:
        return "Web search is off for this run.", [], [], {"structured_ok": True}
    requests = pending_research_requests(state)
    if not requests:
        return "No research requests are pending.", [], [], {"structured_ok": True}
    request_ids = [str(item.get("id", "")) for item in requests]
    prompt = build_researcher_input_prompt(state)
    started = time.time()
    try:
        response = get_responses_client().responses.create(
            model=state["model"],
            instructions=prompt["system"],
            input=prompt["user"],
            tools=[{"type": "web_search", "search_context_size": "medium"}],
            tool_choice="required",
            include=["web_search_call.action.sources"],
            max_tool_calls=settings.max_search_tool_calls,
            max_output_tokens=settings.researcher_max_output_tokens,
            reasoning=Reasoning(effort=state["reasoning_effort"]),
            store=settings.openai_store_responses,
            truncation="disabled",
        )
        elapsed_ms = (time.time() - started) * 1000
        summary, evidence = _extract_response(
            response,
            state["evidence"],
            state["research_passes"] + 1,
            request_ids,
        )
        metrics = extract_responses_metrics(response, elapsed_ms)
        warnings = [] if evidence else ["The web search returned no evidence that could be cited."]
        if metrics["output_incomplete"]:
            warnings.append("The web search response was incomplete. Only the evidence received so far was saved.")
        return summary, evidence, warnings, metrics
    except Exception as exc:
        raise_for_fatal_provider_error(exc)
        # Warn about failed searches so deliberation can continue without claiming new support.
        logger.warning("Researcher web search failed: %s", exc)
        warning = (
            "Web search failed. The discussion will continue using only the supplied information and existing evidence."
        )
        return (
            "",
            [],
            [warning],
            failed_metrics(llm_call_ms=(time.time() - started) * 1000),
        )
