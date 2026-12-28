"""事前登録した日本語の設問と架空資料を検査し、両方式に同じ順で渡す"""

import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
MATERIAL_DIGEST = "2048f2a00e8eaf0abcf5f994ffbf25efc448a64b97d39a7610840094b9a4e0b7"
MODEL = "gpt-6.1-sol"
SINGLE = "single"
PANEL = "deliberation-standard"
FOCUSED = "deliberation-focused"
PANELS = {"standard": PANEL, "focused": FOCUSED}


def digest(data: bytes) -> str:
    """入力バイト列を実行記録と照合する"""
    return hashlib.sha256(data).hexdigest()


def load_cases(base: Path = BASE) -> list[dict]:
    """公開例題の翻訳とは別に、比較計画で指定した原文だけを許可する"""
    data = (base / "baseline-materials.json").read_bytes()
    if digest(data) != MATERIAL_DIGEST:
        raise ValueError("Changed source bundle")
    cases = json.loads(data)["cases"]
    for case in cases:
        original = (base / "inputs" / Path(case["example_file"]).name).read_bytes()
        if digest(original) != case["input_sha256"]:
            raise ValueError("Changed evaluation question")
        case["original"] = original.decode()
    return cases


def fixed_text(case: dict) -> str:
    """元の改行、文書順、制約を維持する。資料に検索日時やURLを補わない"""
    parts = [case["original"], "判断基準", *case["decision_criteria"]]
    for doc in case["sources"]:
        parts.extend([doc["id"], doc["title"], doc["text"], doc["limitations"]])
    return "\n".join(parts)


def schedule(cases: list[dict], profile: str = "standard") -> list[tuple[dict, int, str]]:
    """各事例を3反復し、ケース番号と反復番号の和の偶奇で先行方式を変える"""
    panel = PANELS[profile]
    return [
        (case, repeat, mode)
        for i, case in enumerate(cases, 1)
        for repeat in (1, 2, 3)
        for mode in ((SINGLE, panel) if (i + repeat) % 2 == 0 else (panel, SINGLE))
    ]
