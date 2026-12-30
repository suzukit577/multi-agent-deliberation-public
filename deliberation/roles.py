"""Register specialist perspectives for the dynamic Review Panel."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Perspective:
    """Display name and review responsibilities for a specialist perspective."""

    id: str
    label: str
    mandate: str


PERSPECTIVES = {
    item.id: item
    for item in (
        Perspective(
            "finance", "Finance", "Assess costs, return on investment, budget limits and financial sustainability."
        ),
        Perspective(
            "legal",
            "Legal / Compliance",
            "Assess legal and contractual obligations, policies, accountability and compliance.",
        ),
        Perspective(
            "security",
            "Security",
            "Assess data handling, threats, permissions, auditability and the impact of failures.",
        ),
        Perspective(
            "operations",
            "Operations",
            "Assess procedures, workload, responsibilities and the ability to sustain operations.",
        ),
        Perspective("customer", "Customer", "Assess customer value, experience, fairness and the impact on trust."),
        Perspective(
            "technology", "Technology", "Assess technical feasibility, dependencies, scalability and technical debt."
        ),
        Perspective(
            "change",
            "Change Management",
            "Assess adoption, training, resistance, behavior change and what will sustain it.",
        ),
        Perspective("risk", "Risk", "Assess failure scenarios, early warning signs, mitigations and exit conditions."),
    )
}
PERSPECTIVE_IDS = tuple(PERSPECTIVES)


def normalize_perspectives(values: list[str], limit: int) -> list[str]:
    """Select distinct registered IDs up to the limit and fill gaps with general perspectives."""
    selected: list[str] = []
    for value in values:
        normalized = value.strip().lower()
        if normalized in PERSPECTIVES and normalized not in selected:
            selected.append(normalized)
        if len(selected) >= limit:
            return selected
    # Fall back to execution, risk and technical perspectives in that order if the model output is invalid.
    for fallback in ("operations", "risk", "technology"):
        if fallback not in selected:
            selected.append(fallback)
        if len(selected) >= limit:
            break
    return selected
