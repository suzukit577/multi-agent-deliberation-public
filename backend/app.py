"""Initialize FastAPI and serve the API and production React assets."""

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
    """Own the discussion manager and external resources for the application's lifetime."""
    manager = DiscussionManager()
    application.state.discussion_manager = manager
    try:
        yield
    finally:
        # Keep resource creation out of route imports so the owner can release workers and SQLite.
        manager.shutdown()
        del application.state.discussion_manager


app = FastAPI(
    title="Multi-Agent Deliberation API",
    version="0.4.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# Restrict the Host header to local names because loopback binding alone permits DNS rebinding.
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["127.0.0.1", "localhost"],
)

# Allow only the development Vite origin to access the backend that holds the API key.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "Last-Event-ID"],
    # Expose Location so the cross-origin development client can locate asynchronous resources.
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
    """Return a JSON 404 for unknown API paths in every deployment."""
    # Handle unknown API paths before the SPA fallback so CI without a build returns the same response.
    raise HTTPException(status_code=404, detail="API endpoint not found.")


# Serve production assets on the same origin when available. Development uses Vite's hot reload.
if _FRONTEND_DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=_FRONTEND_DIST / "assets"), name="frontend-assets")

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str) -> FileResponse:
        """Serve index.html for direct navigation to React Router paths."""
        candidate = (_FRONTEND_DIST / path).resolve()
        if path and candidate.is_file() and _FRONTEND_DIST.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(_FRONTEND_DIST / "index.html")
