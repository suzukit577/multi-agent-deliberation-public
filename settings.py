"""環境変数と固定値からアプリの実行パラメータを構築する"""

import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

_ROOT = Path(__file__).resolve().parent


def _environment_flag(name: str, default: bool = False) -> bool:
    """一般的な真偽文字列を環境変数から読み取る"""
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _database_path() -> Path:
    """SQLite保存先を返し、相対pathはrepository root基準へ固定する"""
    configured = Path(os.getenv("APP_DB_PATH", ".data/multi-agent-deliberation.sqlite3")).expanduser()
    # 起動directoryによって別databaseが作られると復元対象が分裂するため基準位置を固定する
    return configured if configured.is_absolute() else (_ROOT / configured).resolve()


class Settings(BaseModel):
    """OpenAI、熟議ワークフロー、構造化出力の上限を保持する"""

    # OpenAI APIへの接続と生成条件
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-6.1-sol").strip() or "gpt-6.1-sol"
    openai_timeout: float = 180.0  # Web検索を含む実行を短いHTTP timeoutで途中終了させない
    openai_max_retries: int = 2  # 一時的な通信障害とrate limitだけをSDK側で吸収する
    openai_store_responses: bool = _environment_flag("OPENAI_STORE_RESPONSES")
    openai_reasoning_effort: str = os.getenv("OPENAI_REASONING_EFFORT", "low").strip().lower() or "low"
    openai_verbosity: str = os.getenv("OPENAI_VERBOSITY", "medium").strip().lower() or "medium"

    # Browser表示とLangGraph checkpointを同じlocal databaseへ保存する
    database_path: Path = _database_path()

    # IntakeとHuman Checkpoint
    max_question_length: int = 1000
    max_context_length: int = 12000
    max_input_items: int = 8
    max_input_item_chars: int = 180
    max_feedback_length: int = 2000
    default_run_profile: str = "standard"

    # 意思決定概要の構造と上限
    facilitator_max_output_tokens: int = 2200
    max_brief_chars: int = 300
    max_brief_items: int = 6
    max_brief_item_chars: int = 180

    # 外部調査と根拠情報の上限
    researcher_max_output_tokens: int = 3200
    max_search_tool_calls: int = 3
    max_evidence_per_pass: int = 8
    max_evidence_total: int = 12
    max_research_requests: int = 24
    max_research_requests_per_pass: int = 4
    max_new_research_requests_per_cycle: int = 3

    # 選択肢比較と熟議内容の上限
    # Responses APIの出力tokenにはreasoningも含まれる。複数案や論点台帳をJSON末尾まで返せる余裕を持たせる
    strategist_max_output_tokens: int = 5200
    reviewer_max_output_tokens: int = 2400
    challenger_max_output_tokens: int = 3000
    synthesis_max_output_tokens: int = 4400
    max_options: int = 4
    max_option_items: int = 5
    max_evaluations: int = 3
    max_deliberation_chars: int = 720
    max_initial_issues: int = 3
    max_new_issues_per_cycle: int = 1
    max_tracked_issues: int = 6

    # 最終的な意思決定記録の上限
    decision_editor_max_output_tokens: int = 4800
    max_record_items: int = 8
    max_record_item_chars: int = 420


settings = Settings()
