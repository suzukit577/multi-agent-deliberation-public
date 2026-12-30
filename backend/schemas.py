"""Define the request schemas accepted by FastAPI."""

from typing import Annotated, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, field_validator

from deliberation.roles import PERSPECTIVE_IDS
from settings import settings

InterventionType = Literal["brief_submission", "decision_submission", "stop_request"]
InputItem = Annotated[str, Field(max_length=settings.max_input_item_chars)]
BriefItem = Annotated[str, Field(max_length=settings.max_brief_item_chars)]
IssueId = Annotated[str, Field(max_length=32)]

# Bound provider settings at the API boundary to keep excessive payloads out of the worker queue.
ModelId = Annotated[str, Field(max_length=120)]
RunProfileName = Literal["focused", "standard", "thorough"]
ReasoningEffortName = Literal["none", "low", "medium"]


def _default_run_profile() -> RunProfileName:
    """Restrict configured run profiles to values the public API accepts."""
    if settings.default_run_profile in {"focused", "standard", "thorough"}:
        return cast(RunProfileName, settings.default_run_profile)
    return "standard"


def _default_reasoning_effort() -> ReasoningEffortName:
    """Restrict configured reasoning effort to values the public API accepts."""
    if settings.openai_reasoning_effort in {"none", "low", "medium"}:
        return cast(ReasoningEffortName, settings.openai_reasoning_effort)
    return "low"


class StrictRequest(BaseModel):
    """Base schema that rejects undeclared request fields."""

    model_config = ConfigDict(extra="forbid")


class DiscussionCreate(StrictRequest):
    """Initial input and OpenAI settings fixed for a new deliberation."""

    question: str = Field(min_length=1, max_length=settings.max_question_length)
    context: str = Field(default="", max_length=settings.max_context_length)
    constraints: list[InputItem] = Field(default_factory=list, max_length=settings.max_input_items)
    stakeholders: list[InputItem] = Field(default_factory=list, max_length=settings.max_input_items)
    run_profile: RunProfileName = _default_run_profile()
    model: ModelId = ""
    reasoning_effort: ReasoningEffortName = _default_reasoning_effort()
    web_search_enabled: bool = True

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        """Reject blank decision questions and return normalized text."""
        # Remove NUL at the boundary because downstream artifacts and providers may treat it as a terminator.
        normalized = value.strip().replace("\x00", "")
        if not normalized:
            raise ValueError("Enter a decision question.")
        return normalized


class BriefSubmission(StrictRequest):
    """Decision Brief reviewed or edited by the user."""

    decision_statement: str = Field(default="", max_length=settings.max_brief_chars)
    scope: str = Field(default="", max_length=settings.max_brief_chars)
    desired_output: str = Field(default="", max_length=settings.max_brief_chars)
    success_state: str = Field(default="", max_length=settings.max_brief_chars)
    decision_criteria: list[BriefItem] = Field(default_factory=list, max_length=settings.max_brief_items)
    constraints: list[BriefItem] = Field(default_factory=list, max_length=settings.max_brief_items)
    research_questions: list[BriefItem] = Field(default_factory=list, max_length=settings.max_brief_items)
    selected_perspectives: list[str] = Field(default_factory=list, max_length=3)

    @field_validator("selected_perspectives")
    @classmethod
    def validate_perspectives(cls, values: list[str]) -> list[str]:
        """Reject unregistered specialist perspective IDs at the API boundary."""
        if any(value not in PERSPECTIVE_IDS for value in values):
            raise ValueError("Select only the review perspectives listed.")
        return values


class DecisionSubmission(StrictRequest):
    """Approval or request for more deliberation at the final Human Checkpoint."""

    action: Literal["accept", "continue"] = "accept"
    feedback: str = Field(default="", max_length=settings.max_feedback_length)
    target_issue_ids: list[IssueId] = Field(default_factory=list, max_length=settings.max_tracked_issues)


class BriefInterventionCreate(StrictRequest):
    """Submit a confirmed or edited Decision Brief."""

    type: Literal["brief_submission"]
    brief: BriefSubmission


class DecisionInterventionCreate(StrictRequest):
    """Approve the final recommendation or request further deliberation."""

    type: Literal["decision_submission"]
    action: Literal["accept", "continue"] = "accept"
    feedback: str = Field(default="", max_length=settings.max_feedback_length)
    target_issue_ids: list[IssueId] = Field(default_factory=list, max_length=settings.max_tracked_issues)


class StopInterventionCreate(StrictRequest):
    """Request a stop while running or awaiting input."""

    type: Literal["stop_request"]


InterventionCreate = Annotated[
    BriefInterventionCreate | DecisionInterventionCreate | StopInterventionCreate,
    Field(discriminator="type"),
]
