"""Turn structured agent output into linked deliberation turns."""

from typing import cast

from deliberation.state import AgentState
from deliberation.turns import append_turn, challenge_turn_content, latest_turn_id, strategy_turn_content
from settings import settings
from utils.output_guard import clean_text


def turns_after_research(
    state: AgentState,
    summary: str,
    research_request_ids: list[str],
    evidence_ids: list[str],
) -> list[dict]:
    """Append the Researcher's summary as evidence for the next proposal and review."""
    return append_turn(
        state,
        speaker="researcher",
        speaker_label="Researcher",
        recipients=["strategist", "review_panel", "challenger"],
        kind="evidence",
        content=summary or "No additional evidence was confirmed.",
        reply_to_ids=[
            value
            for value in (
                latest_turn_id(state, ["human"]),
                latest_turn_id(state, ["facilitator"]),
            )
            if value
        ][:1],
        research_request_ids=research_request_ids,
        evidence_ids=evidence_ids,
    )


def turns_after_strategy(state: AgentState, options: list[dict], strategy: dict, *, response: bool) -> list[dict]:
    """Append a Strategist proposal or rebuttal linked to the relevant turn."""
    cycle = state.get("deliberation_cycles", 0) + 1
    if response:
        challenge = state.get("challenge", {})
        challenge_keys = (
            "critical_challenges",
            "unverified_assumptions",
            "missing_evidence",
            "failure_scenarios",
            "revision_requests",
        )
        # Link directly to the review requesting a response if the Challenger raised no substantive objection.
        response_ids = [str(item.get("feedback_id", "")) for item in strategy.get("feedback_responses", [])]
        feedback_by_id = {str(item.get("id", "")): item for item in state.get("feedback_items", [])}
        reply_to_ids = [
            str(feedback_by_id[item].get("source_turn_id", ""))
            for item in response_ids
            if item in feedback_by_id and feedback_by_id[item].get("source_turn_id")
        ]
        if not reply_to_ids:
            fallback = (
                latest_turn_id(state, ["challenger"], cycle)
                if any(challenge.get(key) for key in challenge_keys)
                else latest_turn_id(state, ["review_panel"], cycle)
            )
            reply_to_ids = [fallback] if fallback else []
        recipients = ["review_panel", "challenger", "facilitator"]
        kind = "response"
        prefix = "Response to objections and revised proposal"
    else:
        reply_to = latest_turn_id(state, ["researcher"], cycle) or latest_turn_id(state, ["facilitator"], cycle - 1)
        reply_to_ids = [reply_to] if reply_to else []
        response_ids = []
        recipients = ["review_panel", "challenger"]
        kind = "proposal"
        prefix = "Provisional proposal"
    recommended_id = str(strategy.get("recommended_option_id", ""))
    recommended = next((item for item in options if item.get("id") == recommended_id), {})
    return append_turn(
        state,
        speaker="strategist",
        speaker_label="Options analyst",
        recipients=recipients,
        kind=kind,
        content=strategy_turn_content(options, strategy, prefix),
        reply_to_ids=reply_to_ids,
        feedback_ids=response_ids,
        issue_ids=[item.get("issue_id", "") for item in strategy.get("issue_responses", [])],
        evidence_ids=recommended.get("evidence_ids", []),
        cycle=cycle,
    )


def turns_after_reviews(state: AgentState, evaluations: list[dict]) -> list[dict]:
    """Append parallel reviews in order as independent replies to the same proposal."""
    cycle = state.get("deliberation_cycles", 0) + 1
    reply_to = latest_turn_id(state, ["strategist"], cycle)
    turns = state.get("deliberation_turns", [])
    for item in evaluations:
        assessment = clean_text(item.get("assessment"), settings.max_deliberation_chars)
        labels = {"concern": "Concern", "condition": "Condition", "evidence_gap": "Evidence gap"}
        details = [
            f"{labels.get(str(feedback.get('category')), 'Finding')}: {feedback.get('text')}"
            for feedback in item.get("feedback_items", [])[:4]
            if feedback.get("text")
        ]
        content = " ".join([assessment, *details]).strip()
        if item.get("status") != "ok":
            content = "The expert review was incomplete."
        turn_state = cast(AgentState, {**state, "deliberation_turns": turns})
        turns = append_turn(
            turn_state,
            speaker="review_panel",
            speaker_label=str(item.get("perspective_label", "Expert review")),
            recipients=["strategist", "challenger"],
            kind="review",
            content=content or "No further findings from this perspective.",
            reply_to_ids=[reply_to] if reply_to else [],
            evidence_ids=item.get("evidence_ids", []),
            cycle=cycle,
        )
    return turns


def turns_after_challenge(state: AgentState, challenge: dict) -> list[dict]:
    """Append the challenge as a reply to this cycle's proposal."""
    cycle = state.get("deliberation_cycles", 0) + 1
    return append_turn(
        state,
        speaker="challenger",
        speaker_label="Critic",
        recipients=["strategist"],
        kind="challenge",
        content=challenge_turn_content(challenge),
        reply_to_ids=[latest_turn_id(state, ["strategist"], cycle)],
        issue_ids=[item.get("issue_id", "") for item in challenge.get("issue_assessments", [])],
        evidence_ids=challenge.get("evidence_ids", []),
        cycle=cycle,
    )


def turns_after_synthesis(state: AgentState, synthesis: dict, issue_ledger: list[dict]) -> list[dict]:
    """Append the Facilitator's synthesis as a reply to the preceding response or challenge."""
    cycle = state.get("deliberation_cycles", 0) + 1
    turn_state = cast(AgentState, {**state, "issue_ledger": issue_ledger})
    recommendation = clean_text(synthesis.get("recommendation"), settings.max_deliberation_chars)
    rationale = clean_text(synthesis.get("rationale"), settings.max_deliberation_chars)
    content = f"Recommendation: {recommendation} — {rationale}" if rationale else f"Recommendation: {recommendation}"
    return append_turn(
        turn_state,
        speaker="facilitator",
        speaker_label="Facilitator",
        recipients=["human"],
        kind="synthesis",
        content=content,
        reply_to_ids=[
            value
            for value in (
                latest_turn_id(state, ["strategist"], cycle),
                latest_turn_id(state, ["challenger"], cycle),
            )
            if value
        ],
        issue_ids=[item.get("id", "") for item in issue_ledger],
        evidence_ids=synthesis.get("evidence_ids", []),
        cycle=cycle,
    )


def turns_after_human_directive(state: AgentState, feedback: str, target_issue_ids: list[str]) -> list[dict]:
    """Record further instructions as a human turn and persist links to the relevant issues."""
    return append_turn(
        state,
        speaker="human",
        speaker_label="You",
        recipients=["researcher", "strategist", "review_panel", "challenger", "facilitator"],
        kind="human",
        content=feedback,
        reply_to_ids=[latest_turn_id(state, ["facilitator"], state.get("deliberation_cycles", 0))],
        issue_ids=target_issue_ids,
        cycle=state.get("deliberation_cycles", 0),
    )
