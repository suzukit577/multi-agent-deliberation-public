"""Evidence更新を参照整合性と件数上限を守ってstateへ反映する"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from settings import settings


@dataclass(frozen=True, slots=True)
class EvidenceMergeResult:
    """Evidence統合後の一覧と、上限により除外・置換したIDを保持する"""

    items: list[dict]
    discarded_ids: list[str]
    evicted_ids: list[str]


def referenced_evidence_ids(state: Mapping[str, Any]) -> set[str]:
    """構造化state内のEvidence参照を再帰的に収集する"""
    found: set[str] = set()

    def collect(value: object) -> None:
        """入れ子の公開契約からEvidence ID配列だけを収集する"""
        if isinstance(value, dict):
            for key, child in value.items():
                if key in {"evidence_ids", "supporting_evidence_ids"} and isinstance(child, list):
                    found.update(str(item) for item in child if item)
                else:
                    collect(child)
        elif isinstance(value, list):
            for child in value:
                collect(child)

    # Evidence自身のIDを参照と誤認しないよう、Evidence一覧を除いたstateだけを走査する
    collect({key: value for key, value in state.items() if key != "evidence"})
    return found


def merge_evidence(
    existing: list[dict],
    updates: list[dict],
    *,
    protected_ids: set[str] | None = None,
) -> EvidenceMergeResult:
    """既存参照を保護しつつEvidenceを置換し、追加不能なIDを明示する"""
    merged = [dict(item) for item in existing]
    protected = protected_ids or set()
    discarded: list[str] = []
    evicted: list[str] = []
    evictable_indices = [index for index, item in enumerate(merged) if str(item.get("id", "")) not in protected]

    for update in updates:
        evidence_id = str(update.get("id", ""))
        if not evidence_id:
            continue
        positions = {str(item.get("id", "")): index for index, item in enumerate(merged)}
        if evidence_id in positions:
            update_index = positions[evidence_id]
            merged[update_index] = dict(update)
            # 今回更新したEvidenceを同じpassの後続項目で再置換しない
            evictable_indices = [index for index in evictable_indices if index != update_index]
            continue
        if len(merged) < settings.max_evidence_total:
            merged.append(dict(update))
            continue

        # 上限到達時も参照中の根拠を壊さず、最も古い未参照Evidenceだけを置き換える
        if not evictable_indices:
            discarded.append(evidence_id)
            continue
        evict_index = evictable_indices.pop(0)
        evicted.append(str(merged[evict_index].get("id", "")))
        merged[evict_index] = dict(update)

    return EvidenceMergeResult(merged, discarded, evicted)
