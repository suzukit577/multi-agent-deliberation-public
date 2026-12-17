"""UIとCLIで共有するデモテーマファイルの読み込み"""

from functools import cache
from pathlib import Path


# 例題は実行中に変化しない静的資産なので、API要求ごとのファイルI/Oを避ける
@cache
def load_examples() -> dict[str, tuple[str, str]]:
    """各ファイルの1行目をラベル、残りをテーマ本文として返す"""
    examples_dir = Path(__file__).resolve().parents[1] / "examples"
    result: dict[str, tuple[str, str]] = {}
    if not examples_dir.is_dir():
        return result
    for path in sorted(examples_dir.glob("*.txt")):
        content = path.read_text(encoding="utf-8").strip()
        if not content:
            continue
        lines = content.split("\n", 1)
        label = lines[0].strip()
        # 1行だけのファイルも選択不能にせず、その行を表示名と本文の両方へ使う
        text = lines[1].strip() if len(lines) > 1 else label
        result[path.stem.removeprefix("theme_")] = (label, text)
    return result
