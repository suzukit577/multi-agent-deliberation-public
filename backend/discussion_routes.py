"""Expose discussion sessions over REST and SSE and provide artifact downloads."""

import asyncio
import json
from typing import Annotated, cast

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from fastapi.responses import StreamingResponse

from backend.manager import DiscussionManager
from backend.schemas import DiscussionCreate, InterventionCreate
from backend.session import DiscussionConfigurationError, DiscussionNotFoundError, InvalidDiscussionStateError
from backend.view_models import DiscussionView
from services.discussion_models import DiscussionInputError
from utils.decision_artifacts import build_markdown_report, build_trace_json

router = APIRouter(prefix="/api/v1/discussions", tags=["discussions"])


def get_discussion_manager(request: Request) -> DiscussionManager:
    """Return the application-owned discussion manager for this request."""
    manager = getattr(request.app.state, "discussion_manager", None)
    if manager is None:
        # Treat access outside the application lifespan as an ownership error and avoid lazy initialization.
        raise RuntimeError("DiscussionManager has not been initialized.")
    return cast(DiscussionManager, manager)


ManagerDependency = Annotated[DiscussionManager, Depends(get_discussion_manager)]


def view_or_404(discussion_id: str, manager: DiscussionManager) -> DiscussionView:
    """Translate unknown discussion IDs into HTTP 404 responses."""
    try:
        return manager.view(discussion_id)
    except DiscussionNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Discussion not found.") from exc


@router.post("", response_model=DiscussionView, status_code=status.HTTP_202_ACCEPTED)
def create_discussion(payload: DiscussionCreate, response: Response, manager: ManagerDependency) -> DiscussionView:
    """Create a discussion and start its background run."""
    try:
        view = manager.create(payload)
        response.headers["Location"] = f"/api/v1/discussions/{view.id}"
        return view
    except DiscussionConfigurationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/{discussion_id}", response_model=DiscussionView)
def get_discussion(discussion_id: str, manager: ManagerDependency) -> DiscussionView:
    """Return a snapshot for reconnecting or reloading."""
    return view_or_404(discussion_id, manager)


@router.get("/{discussion_id}/events")
async def discussion_events(
    discussion_id: str,
    manager: ManagerDependency,
    last_event_id: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
    after: Annotated[int, Query(ge=0)] = 0,
) -> StreamingResponse:
    """Stream discussion events after the requested position over Server-Sent Events."""
    view_or_404(discussion_id, manager)
    try:
        # Start from the query parameter on first connection and Last-Event-ID on browser reconnects.
        cursor = max(after, int(last_event_id or 0))
    except ValueError:
        cursor = 0

    async def event_stream():
        """Include event IDs in deltas so clients can resume after disconnection."""
        nonlocal cursor
        idle_ticks = 0
        while True:
            try:
                events, terminal = manager.events_after(discussion_id, cursor)
            except DiscussionNotFoundError:
                return
            if events:
                idle_ticks = 0
                for event in events:
                    cursor = int(event["id"])
                    payload = json.dumps(event["data"], ensure_ascii=False, default=str)
                    yield f"id: {cursor}\nevent: {event['type']}\ndata: {payload}\n\n"
            elif terminal:
                return
            else:
                idle_ticks += 1
                if idle_ticks >= 15:
                    # Keep idle proxies connected without sending spurious message events to React.
                    yield ": keep-alive\n\n"
                    idle_ticks = 0
            await asyncio.sleep(0.2)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/{discussion_id}/interventions", response_model=DiscussionView, status_code=status.HTTP_202_ACCEPTED)
def create_intervention(
    discussion_id: str,
    payload: InterventionCreate,
    response: Response,
    manager: ManagerDependency,
) -> DiscussionView:
    """Accept Human Checkpoint input or a stop request as an intervention."""
    try:
        view = manager.create_intervention(discussion_id, payload)
        response.headers["Location"] = f"/api/v1/discussions/{discussion_id}"
        return view
    except DiscussionNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Discussion not found.") from exc
    except DiscussionInputError as exc:
        # Resume commands depend on the current checkpoint. Return 422 for invalid state-dependent input.
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except InvalidDiscussionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.delete("/{discussion_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_discussion(discussion_id: str, manager: ManagerDependency) -> Response:
    """Delete a finished discussion from memory and checkpoint storage."""
    try:
        manager.delete(discussion_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except DiscussionNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Discussion not found.") from exc
    except InvalidDiscussionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/{discussion_id}/report")
def download_report(discussion_id: str, manager: ManagerDependency) -> Response:
    """Return the discussion as a Markdown artifact."""
    view = view_or_404(discussion_id, manager)
    if view.state is None:
        raise HTTPException(status_code=409, detail="The report is not ready yet.")
    return Response(
        content=build_markdown_report(
            view.state.model_dump(),
            [message.model_dump(exclude_none=True) for message in view.messages],
        ),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="decision-{discussion_id[:8]}.md"'},
    )


@router.get("/{discussion_id}/trace")
def download_trace(discussion_id: str, manager: ManagerDependency) -> Response:
    """Return state, prompts and metrics as a JSON artifact."""
    view = view_or_404(discussion_id, manager)
    if view.state is None:
        raise HTTPException(status_code=409, detail="The run trace is not ready yet.")
    return Response(
        # Convert to JSON-compatible values at the schema boundary to keep the artifact layer independent of Pydantic.
        content=build_trace_json(
            view.state.model_dump(),
            [message.model_dump(exclude_none=True) for message in view.messages],
            [intervention.model_dump(mode="json") for intervention in view.interventions],
        ),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="decision-{discussion_id[:8]}-trace.json"'},
    )
