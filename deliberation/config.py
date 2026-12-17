"""熟議実行プロファイルとbudgetの設定契約を提供する"""

from dataclasses import dataclass

from settings import settings


@dataclass(frozen=True, slots=True)
class RunProfile:
    """専門レビュー数、最低検討回数、再検討上限を束ねた実行モード"""

    label: str
    description: str
    reviewer_count: int
    min_deliberation_cycles: int
    max_deliberation_cycles: int
    max_research_passes: int
    max_human_continuations: int


RUN_PROFILES = {
    "focused": RunProfile(
        label="短時間",
        description="2つの専門視点で1回比較し、短時間で判断材料を作ります。",
        reviewer_count=2,
        min_deliberation_cycles=1,
        max_deliberation_cycles=1,
        max_research_passes=1,
        max_human_continuations=1,
    ),
    "standard": RunProfile(
        label="標準",
        description="2回検討し、重大論点や論点の抜け・重複が残れば3回目を行います。",
        reviewer_count=3,
        min_deliberation_cycles=2,
        max_deliberation_cycles=3,
        max_research_passes=2,
        max_human_continuations=2,
    ),
    "thorough": RunProfile(
        label="詳細",
        description="3回検討し、重大論点や論点の抜け・重複が残れば4回目を行います。",
        reviewer_count=3,
        min_deliberation_cycles=3,
        max_deliberation_cycles=4,
        max_research_passes=3,
        max_human_continuations=3,
    ),
}


def get_run_profile(name: str) -> RunProfile:
    """未知の名前では既定モードへfallbackして実行プロファイルを返す"""
    return RUN_PROFILES.get(name, RUN_PROFILES[settings.default_run_profile])


def normalize_run_profile(name: str) -> str:
    """未知の実行モード名を既定モードへ正規化する"""
    return name if name in RUN_PROFILES else settings.default_run_profile
