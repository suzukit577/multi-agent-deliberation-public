"""Apply evidence updates while preserving references and the item limit."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from settings import settings


@dataclass(frozen=True, slots=True)
class EvidenceMergeResult:
    """Merged evidence and the IDs dropped or replaced at capacity."""

    items: list[dict]
    discarded_ids: list[str]
    evicted_ids: list[str]


def referenced_evidence_ids(state: Mapping[str, Any]) -> set[str]:
    """Collect evidence references recursively from structured state."""
    found: set[str] = set()

    def collect(value: object) -> None:
        """Collect only arrays of evidence IDs from nested public views."""
        if isinstance(value, dict):
            for key, child in value.items():
                if key in {"evidence_ids", "supporting_evidence_ids"} and isinstance(child, list):
                    found.update(str(item) for item in child if item)
                else:
                    collect(child)
        elif isinstance(value, list):
            for child in value:
                collect(child)

    # Skip the evidence list so entries' own IDs cannot count as references.
    collect({key: value for key, value in state.items() if key != "evidence"})
    return found


def merge_evidence(
    existing: list[dict],
    updates: list[dict],
    *,
    protected_ids: set[str] | None = None,
) -> EvidenceMergeResult:
    """Replace evidence without breaking references and report IDs that could not be added."""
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
            # Protect evidence updated earlier in the same pass from replacement.
            evictable_indices = [index for index in evictable_indices if index != update_index]
            continue
        if len(merged) < settings.max_evidence_total:
            merged.append(dict(update))
            continue

        # At capacity, replace only the oldest unreferenced item to preserve active citations.
        if not evictable_indices:
            discarded.append(evidence_id)
            continue
        evict_index = evictable_indices.pop(0)
        evicted.append(str(merged[evict_index].get("id", "")))
        merged[evict_index] = dict(update)

    return EvidenceMergeResult(merged, discarded, evicted)
