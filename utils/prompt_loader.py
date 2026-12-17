"""外部promptテンプレートをプロセス内キャッシュ付きで読み込む"""

from functools import cache
from pathlib import Path

_PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


# promptは実行中に不変として扱い、複数agent・複数sessionからの重複読み込みを避ける
@cache
def load_prompt(name: str) -> str:
    """prompts/<name>.txtを読み込んで返す。同一nameはcacheで再読込しない"""
    return (_PROMPTS_DIR / f"{name}.txt").read_text(encoding="utf-8")
