"""Build a LangGraph workflow with research, comparison, challenges and Human Checkpoints."""

from functools import partial

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from deliberation.feedback import actionable_feedback_items
from deliberation.issues import has_blocking_issues, issue_audit_needs_review
from deliberation.nodes import (
    ModelFactory,
    node_brief_review,
    node_challenger,
    node_decision_editor,
    node_decision_review,
    node_facilitator_brief,
    node_facilitator_synthesis,
    node_researcher,
    node_review_panel,
    node_strategist,
    node_strategist_response,
)
from deliberation.research_backlog import pending_research_requests
from deliberation.state import AgentState


def route_after_brief(state: AgentState) -> str:
    """Choose the Researcher only when search is enabled and requests are pending."""
    return "research" if state["web_search_enabled"] and pending_research_requests(state) else "deliberate"


def route_after_synthesis(state: AgentState) -> str:
    """Check research needs, minimum cycles and unresolved issues before human review."""
    if (
        state["synthesis"].get("needs_more_research")
        and pending_research_requests(state)
        and state["research_passes"] < state["max_research_passes"]
    ):
        return "research"
    # After filling evidence gaps, revise the challenged proposal before presenting it for approval.
    if state.get("deliberation_cycles", 0) < state.get("min_deliberation_cycles", 1):
        return "deliberate"
    # Include gaps and duplication in revision decisions and return control to the user at the limit.
    needs_revision = has_blocking_issues(state) or issue_audit_needs_review(state)
    if needs_revision and state.get("deliberation_cycles", 0) < state.get("max_deliberation_cycles", 1):
        return "deliberate"
    return "checkpoint"


def route_after_challenger(state: AgentState) -> str:
    """Request a Strategist reply in this cycle only for substantive findings."""
    return "respond" if actionable_feedback_items(state) else "synthesize"


def route_after_decision(state: AgentState) -> str:
    """Route human approval or a request for more deliberation to the next node."""
    if state["decision_action"] == "accept":
        return "finalize"
    if (
        state["web_search_enabled"]
        and pending_research_requests(state)
        and state["research_passes"] < state["max_research_passes"]
    ):
        return "research"
    return "deliberate"


def build_graph(checkpointer: BaseCheckpointSaver | None = None, *, model_factory: ModelFactory | None = None):
    """Build a graph that can be observed and stopped between nodes with the given checkpointer."""
    graph = StateGraph(AgentState)
    for name, function in (
        ("facilitator_brief", node_facilitator_brief),
        ("brief_review", node_brief_review),
        ("researcher", node_researcher),
        ("strategist", node_strategist),
        ("review_panel", node_review_panel),
        ("challenger", node_challenger),
        ("strategist_response", node_strategist_response),
        ("facilitator_synthesis", node_facilitator_synthesis),
        ("decision_review", node_decision_review),
        ("decision_editor", node_decision_editor),
    ):
        # Inject metered models only into generation nodes for the fixed-source comparison.
        if model_factory is not None and name not in {"brief_review", "researcher", "decision_review"}:
            graph.add_node(name, partial(function, model_factory=model_factory))
        else:
            graph.add_node(name, function)

    graph.add_edge(START, "facilitator_brief")
    graph.add_edge("facilitator_brief", "brief_review")
    graph.add_conditional_edges(
        "brief_review", route_after_brief, {"research": "researcher", "deliberate": "strategist"}
    )
    graph.add_edge("researcher", "strategist")
    graph.add_edge("strategist", "review_panel")
    graph.add_edge("review_panel", "challenger")
    graph.add_conditional_edges(
        "challenger",
        route_after_challenger,
        {"respond": "strategist_response", "synthesize": "facilitator_synthesis"},
    )
    graph.add_edge("strategist_response", "facilitator_synthesis")
    graph.add_conditional_edges(
        "facilitator_synthesis",
        route_after_synthesis,
        {"research": "researcher", "deliberate": "strategist", "checkpoint": "decision_review"},
    )
    graph.add_conditional_edges(
        "decision_review",
        route_after_decision,
        {"research": "researcher", "deliberate": "strategist", "finalize": "decision_editor"},
    )
    graph.add_edge("decision_editor", END)

    # Use agent nodes as execution boundaries because interrupt nodes pause internally.
    return graph.compile(
        # Keep CLI and unit test runs in process unless explicitly configured otherwise.
        checkpointer=checkpointer or MemorySaver(),
        interrupt_before=[
            "researcher",
            "strategist",
            "review_panel",
            "challenger",
            "strategist_response",
            "facilitator_synthesis",
            "decision_editor",
        ],
    )
