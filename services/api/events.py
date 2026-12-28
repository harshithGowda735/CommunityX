import asyncio
import json
import os
from datetime import UTC, datetime
from typing import Any

import redis


CHANNEL_PREFIX = "sakhie:mother:"


class EventHub:
    """In-process async fanout with best-effort Redis pub/sub publishing."""

    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[dict[str, Any]]]] = {}

    def subscribe(self, mother_id: str) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=100)
        self._subscribers.setdefault(mother_id, set()).add(queue)
        return queue

    def unsubscribe(self, mother_id: str, queue: asyncio.Queue[dict[str, Any]]) -> None:
        subs = self._subscribers.get(mother_id)
        if not subs:
            return
        subs.discard(queue)
        if not subs:
            self._subscribers.pop(mother_id, None)

    def publish(self, mother_id: str, event_type: str, payload: dict[str, Any]) -> None:
        message = {
            "event": event_type,
            "mother_id": mother_id,
            "timestamp": datetime.now(UTC).isoformat(),
            "data": payload,
        }
        # In-process SSE delivery
        for queue in list(self._subscribers.get(mother_id, ())):
            try:
                queue.put_nowait(message)
            except asyncio.QueueFull:
                try:
                    queue.get_nowait()
                    queue.put_nowait(message)
                except Exception:
                    pass

        # Best-effort Redis publish for multi-worker setups
        redis_url = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0")
        try:
            client = redis.Redis.from_url(redis_url, socket_connect_timeout=1, socket_timeout=1)
            client.publish(f"{CHANNEL_PREFIX}{mother_id}", json.dumps(message))
            client.close()
        except Exception:
            pass


hub = EventHub()
