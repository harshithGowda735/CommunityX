import json
import os
from typing import Any

import redis.asyncio as aioredis

SESSION_TTL_SECONDS = int(os.environ.get("SAKHIE_SESSION_STATE_TTL_SECONDS", "3600"))


class SessionStateStore:
    """Shared session-state store keyed by Voqalize session.id.

    Uses Redis when REDIS_URL is configured so state survives socket drops
    and multi-instance production deployments. When REDIS_URL is absent,
    redial MUST remain disabled for multi-instance production safety.
    """

    def __init__(self, redis_url: str | None = None) -> None:
        self.redis_url = (redis_url if redis_url is not None else os.environ.get("REDIS_URL", "")).strip()
        self._client: aioredis.Redis | None = None
        if self.redis_url:
            self._client = aioredis.from_url(
                self.redis_url,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )

    @property
    def is_shared_persistent(self) -> bool:
        return self._client is not None

    def _key(self, session_id: str) -> str:
        return f"sakhie:brain:session:{session_id}"

    async def load(self, session_id: str) -> dict[str, Any] | None:
        if not self._client or not session_id:
            return None
        try:
            raw = await self._client.get(self._key(session_id))
            if not raw:
                return None
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, dict) else None
        except Exception as exc:
            print(f"[brain] session_store load failed: {type(exc).__name__}", flush=True)
            return None

    async def save(self, session_id: str, state: dict[str, Any]) -> bool:
        if not self._client or not session_id:
            return False
        try:
            await self._client.setex(
                self._key(session_id),
                SESSION_TTL_SECONDS,
                json.dumps(state),
            )
            return True
        except Exception as exc:
            print(f"[brain] session_store save failed: {type(exc).__name__}", flush=True)
            return False

    async def delete(self, session_id: str) -> None:
        if not self._client or not session_id:
            return
        try:
            await self._client.delete(self._key(session_id))
        except Exception as exc:
            print(f"[brain] session_store delete failed: {type(exc).__name__}", flush=True)

    async def ping(self) -> bool:
        if not self._client:
            return False
        try:
            return bool(await self._client.ping())
        except Exception:
            return False
