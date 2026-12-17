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
        Perspective("finance", "Finance", "費用、投資対効果、予算制約、財務上の持続性を評価する。"),
        Perspective("legal", "Legal / Compliance", "法令、契約、規程、説明責任、コンプライアンスを評価する。"),
        Perspective("security", "Security", "情報管理、脅威、権限、監査可能性、障害時影響を評価する。"),
        Perspective("operations", "Operations", "実行手順、運用負荷、責任分界、継続可能性を評価する。"),
        Perspective("customer", "Customer", "顧客価値、利用体験、公平性、信頼への影響を評価する。"),
        Perspective("technology", "Technology", "実装可能性、依存関係、拡張性、技術負債を評価する。"),
        Perspective("change", "Change Management", "導入、教育、抵抗、行動変容、定着条件を評価する。"),
        Perspective("risk", "Risk", "失敗シナリオ、早期警戒指標、緩和策、撤退条件を評価する。"),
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
