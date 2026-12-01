"""SSE olay veriyolu — canlı render, senaryo, eleştirmen ve yayın olayları."""
from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from typing import Any


class EventBus:
    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue[dict[str, Any]]] = set()
        self._lock = asyncio.Lock()

    async def subscribe(self) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=256)
        async with self._lock:
            self._subscribers.add(queue)
        return queue

    async def unsubscribe(self, queue: asyncio.Queue[dict[str, Any]]) -> None:
        async with self._lock:
            self._subscribers.discard(queue)

    async def publish(self, event: str, payload: dict[str, Any] | None = None) -> None:
        message = {
            "event": event,
            "payload": payload or {},
            "ts": datetime.now(timezone.utc).isoformat(),
        }
        dead: list[asyncio.Queue] = []
        for queue in list(self._subscribers):
            try:
                queue.put_nowait(message)
            except asyncio.QueueFull:
                dead.append(queue)
        for queue in dead:
            await self.unsubscribe(queue)

    def publish_nowait(self, event: str, payload: dict[str, Any] | None = None) -> None:
        message = {
            "event": event,
            "payload": payload or {},
            "ts": datetime.now(timezone.utc).isoformat(),
        }
        for queue in list(self._subscribers):
            try:
                queue.put_nowait(message)
            except asyncio.QueueFull:
                pass


bus = EventBus()


def encode_sse(event: str, payload: dict[str, Any] | None = None) -> str:
    data = json.dumps({"event": event, "payload": payload or {}}, ensure_ascii=False)
    return f"event: {event}\ndata: {data}\n\n"
