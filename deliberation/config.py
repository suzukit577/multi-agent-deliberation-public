"""Define run profiles and budget settings."""

from dataclasses import dataclass

from settings import settings


@dataclass(frozen=True, slots=True)
class RunProfile:
    """Profile combining the number of reviews, minimum cycles and reconsideration limit."""

    label: str
    description: str
    reviewer_count: int
    min_deliberation_cycles: int
    max_deliberation_cycles: int
    max_research_passes: int
    max_human_continuations: int


RUN_PROFILES = {
    "focused": RunProfile(
        label="Quick",
        description="One round with two expert perspectives.",
        reviewer_count=2,
        min_deliberation_cycles=1,
        max_deliberation_cycles=1,
        max_research_passes=1,
        max_human_continuations=1,
    ),
    "standard": RunProfile(
        label="Standard",
        description="Two rounds, plus a third if major issues, omissions or overlaps remain.",
        reviewer_count=3,
        min_deliberation_cycles=2,
        max_deliberation_cycles=3,
        max_research_passes=2,
        max_human_continuations=2,
    ),
    "thorough": RunProfile(
        label="Extended",
        description="Three rounds, plus a fourth if major issues, omissions or overlaps remain.",
        reviewer_count=3,
        min_deliberation_cycles=3,
        max_deliberation_cycles=4,
        max_research_passes=3,
        max_human_continuations=3,
    ),
}


def get_run_profile(name: str) -> RunProfile:
    """Look up a run profile and use the default for unknown names."""
    return RUN_PROFILES.get(name, RUN_PROFILES[settings.default_run_profile])


def normalize_run_profile(name: str) -> str:
    """Map unknown profile names to the default."""
    return name if name in RUN_PROFILES else settings.default_run_profile
