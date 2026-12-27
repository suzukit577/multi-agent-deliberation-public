"""動的Review Panelが選択できる専門視点を登録する"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Perspective:
    """専門視点の表示名とレビュー責務を保持する"""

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
    """登録済みIDを重複なく上限まで返し、不足時は汎用視点で補う"""
    selected: list[str] = []
    for value in values:
        normalized = value.strip().lower()
        if normalized in PERSPECTIVES and normalized not in selected:
            selected.append(normalized)
        if len(selected) >= limit:
            return selected
    # モデル出力が不正でも実行・リスク・技術の順で最低限のレビューを成立させる
    for fallback in ("operations", "risk", "technology"):
        if fallback not in selected:
            selected.append(fallback)
        if len(selected) >= limit:
            break
    return selected
