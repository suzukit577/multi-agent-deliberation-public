"""`python -m backend`でAPIとproduction buildを起動する"""

import os
from pathlib import Path

import uvicorn
from dotenv import load_dotenv

_DEFAULT_PORT = 8000


def server_port() -> int:
    """環境変数の有効なTCP portを返し、不正値は既定値へ戻す"""
    # uvicornがbackend.appをimportする前にportを読むため、entrypoint側で.envを先に反映する
    load_dotenv(Path.cwd() / ".env", override=False)
    try:
        port = int(os.getenv("APP_PORT", str(_DEFAULT_PORT)))
    except ValueError:
        return _DEFAULT_PORT
    return port if 1 <= port <= 65535 else _DEFAULT_PORT


def main() -> None:
    """loopback限定でFastAPIサーバーを起動する"""
    # portは変更可能にするがhostは固定し、設定ミスによる未認証APIの外部公開を避ける
    uvicorn.run(
        "backend.app:app",
        host="127.0.0.1",
        port=server_port(),
        reload=False,
        timeout_graceful_shutdown=10,
    )


# import時にサーバーを起動せず、テストがappを安全に読み込めるようにする
if __name__ == "__main__":
    main()
