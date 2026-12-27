"""議論セッションのREST、SSE、成果物ダウンロードAPIを提供する"""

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
    """lifespanが所有する議論managerをrequest単位で返す"""
    manager = getattr(request.app.state, "discussion_manager", None)
    if manager is None:
        # lifespan外の直接呼び出しを暗黙に初期化せず、resource ownershipの誤りとして扱う
        raise RuntimeError("DiscussionManager has not been initialized.")
    return cast(DiscussionManager, manager)


ManagerDependency = Annotated[DiscussionManager, Depends(get_discussion_manager)]


def view_or_404(discussion_id: str, manager: DiscussionManager) -> DiscussionView:
    """managerの不明IDを公開用HTTP 404へ変換する"""
    try:
        return manager.view(discussion_id)
    except DiscussionNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Discussion not found.") from exc


@router.post("", response_model=DiscussionView, status_code=status.HTTP_202_ACCEPTED)
def create_discussion(payload: DiscussionCreate, response: Response, manager: ManagerDependency) -> DiscussionView:
    """新しい議論を作成してバックグラウンド実行を開始する"""
    try:
        view = manager.create(payload)
        response.headers["Location"] = f"/api/v1/discussions/{view.id}"
        return view
    except DiscussionConfigurationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/{discussion_id}", response_model=DiscussionView)
def get_discussion(discussion_id: str, manager: ManagerDependency) -> DiscussionView:
    """再接続・再読み込み用の議論snapshotを返す"""
    return view_or_404(discussion_id, manager)


@router.get("/{discussion_id}/events")
async def discussion_events(
    discussion_id: str,
    manager: ManagerDependency,
    last_event_id: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
    after: Annotated[int, Query(ge=0)] = 0,
) -> StreamingResponse:
    """指定位置以降の議論イベントをServer-Sent Eventsで配信する"""
    view_or_404(discussion_id, manager)
    try:
        # 初回接続はquery、ブラウザーによる自動再接続はLast-Event-IDから継続する
        cursor = max(after, int(last_event_id or 0))
    except ValueError:
        cursor = 0

    async def event_stream():
        """切断後の再接続に備えてevent ID付きで差分を送る"""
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
                    # proxyのidle timeoutを避けるが、Reactへ不要なmessageイベントは発生させない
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
    """Human Checkpoint入力または停止要求を介入resourceとして受理する"""
    try:
        view = manager.create_intervention(discussion_id, payload)
        response.headers["Location"] = f"/api/v1/discussions/{discussion_id}"
        return view
    except DiscussionNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Discussion not found.") from exc
    except DiscussionInputError as exc:
        # 再開指示は現在のcheckpointに依存するため、schemaだけで判定できない不正値を422へ揃える
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except InvalidDiscussionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.delete("/{discussion_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_discussion(discussion_id: str, manager: ManagerDependency) -> Response:
    """終了済み議論をメモリとcheckpointから削除する"""
    try:
        manager.delete(discussion_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except DiscussionNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Discussion not found.") from exc
    except InvalidDiscussionStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/{discussion_id}/report")
def download_report(discussion_id: str, manager: ManagerDependency) -> Response:
    """議論内容をMarkdown成果物として返す"""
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
    """議論state・prompt・メトリクスをJSON成果物として返す"""
    view = view_or_404(discussion_id, manager)
    if view.state is None:
        raise HTTPException(status_code=409, detail="The run trace is not ready yet.")
    return Response(
        # 成果物層はPydanticへ依存させず、schema境界でJSON互換表現へ落とす
        content=build_trace_json(
            view.state.model_dump(),
            [message.model_dump(exclude_none=True) for message in view.messages],
            [intervention.model_dump(mode="json") for intervention in view.interventions],
        ),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="decision-{discussion_id[:8]}-trace.json"'},
    )
