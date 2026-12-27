"""FastAPIアプリを初期化し、APIとproduction用React assetsを公開する"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend.discussion_routes import router as discussion_router
from backend.manager import DiscussionManager
from backend.system_routes import router as system_router

_ROOT = Path(__file__).resolve().parents[1]
_FRONTEND_DIST = _ROOT / "frontend" / "dist"


@asynccontextmanager
async def lifespan(application: FastAPI):
    """アプリと同じ寿命で議論managerと外部resourceを所有する"""
    manager = DiscussionManager()
    application.state.discussion_manager = manager
    try:
        yield
    finally:
        # route importにresource生成を持たせず、workerとSQLiteを必ず起動元で解放する
        manager.shutdown()
        del application.state.discussion_manager


app = FastAPI(
    title="Multi-Agent Deliberation API",
    version="0.4.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# loopback bindだけではDNS rebindingを防げないため、browserが送るHostもlocal名へ限定する
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["127.0.0.1", "localhost"],
)

# 開発時のViteだけを許可し、APIキーを持つbackendを任意originから呼べる状態にしない
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "Last-Event-ID"],
    # 開発時の別origin clientも、非同期resourceの参照先をLocationから取得できるようにする
    expose_headers=["Location"],
)
app.include_router(system_router)
app.include_router(discussion_router)


@app.api_route(
    "/api/{path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    include_in_schema=False,
)
def unknown_api(path: str) -> None:
    """未登録のAPI pathへ、配布形態に依存しないJSON 404を返す"""
    # SPA buildがないCIでも同じ公開契約を保つため、frontend fallbackより先にAPI名前空間を閉じる
    raise HTTPException(status_code=404, detail="API endpoint not found.")


# production buildがある場合だけ同一originで配信し、開発時はViteのHMRを使用する
if _FRONTEND_DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=_FRONTEND_DIST / "assets"), name="frontend-assets")

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str) -> FileResponse:
        """React Routerの直接アクセスをindex.htmlへfallbackする"""
        candidate = (_FRONTEND_DIST / path).resolve()
        if path and candidate.is_file() and _FRONTEND_DIST.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(_FRONTEND_DIST / "index.html")
