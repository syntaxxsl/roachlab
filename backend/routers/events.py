"""Sunucu tarafı olay akışı (SSE)."""
from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from ..services.event_bus import bus

router = APIRouter(prefix="/api", tags=["events"])


@router.get("/events")
async def stream_events(request: Request):
    queue = await bus.subscribe()

    async def generator():
        try:
            yield ": connected\n\n"
            hello = {"event": "stream.ready", "payload": {"ok": True}}
            yield f"event: stream.ready\ndata: {json.dumps(hello, ensure_ascii=False)}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    message = await asyncio.wait_for(queue.get(), timeout=15)
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
                    continue
                yield (
                    f"event: {message['event']}\n"
                    f"data: {json.dumps(message, ensure_ascii=False)}\n\n"
                )
        finally:
            await bus.unsubscribe(queue)

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
