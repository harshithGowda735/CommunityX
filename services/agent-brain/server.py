import os
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from voqalize.sdk import run_session

from brain import SakhieBrain
from session_store import SessionStateStore

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

app = FastAPI(title="Sakhie Voqalize Brain (Inbound Production Server)")
store = SessionStateStore()


class FastAPIWebSocketChannel:
    """Adapter matching voqalize.sdk.Channel for FastAPI binary WebSockets."""

    def __init__(self, ws: WebSocket) -> None:
        self._ws = ws

    async def send(self, data: bytes) -> None:
        await self._ws.send_bytes(data)

    async def recv(self) -> bytes:
        return await self._ws.receive_bytes()


def _provider_flags() -> dict[str, Any]:
    redial_requested = os.environ.get("SAKHIE_ENABLE_REDIAL", "false").strip().lower() == "true"
    return {
        "voqalize_agent_id_configured": bool(os.environ.get("VOQALIZE_AGENT_ID", "").strip()),
        "groq_api_key_configured": bool(os.environ.get("GROQ_API_KEY", "").strip()),
        "sakhie_api_base_url_configured": bool(os.environ.get("SAKHIE_API_BASE_URL", "").strip()),
        "sakhie_brain_token_configured": bool(os.environ.get("SAKHIE_BRAIN_TOKEN", "").strip()),
        "redis_configured": store.is_shared_persistent,
        "redial_enabled": bool(redial_requested and store.is_shared_persistent),
        "inbound_unverified_allowed": False,
    }


@app.get("/health/live")
async def health_live():
    """Liveness probe: confirms the Brain process is running."""
    return {"status": "alive", "service": "sakhie-agent-brain"}


@app.get("/health/ready")
async def health_ready():
    """Readiness probe: verifies required config & dependencies without leaking secrets."""
    flags = _provider_flags()
    missing: list[str] = []
    if not flags["voqalize_agent_id_configured"]:
        missing.append("VOQALIZE_AGENT_ID")
    if not flags["groq_api_key_configured"]:
        missing.append("GROQ_API_KEY")

    redis_ok = True
    if store.is_shared_persistent:
        redis_ok = await store.ping()

    ready = (len(missing) == 0) and redis_ok
    payload = {
        "status": "ready" if ready else "not_ready",
        "missing_required_config": missing,
        "redis_healthy": redis_ok if store.is_shared_persistent else "not_configured",
        "redial_enabled": flags["redial_enabled"],
    }
    return JSONResponse(status_code=200 if ready else 503, content=payload)


@app.get("/health/providers")
async def health_providers():
    """Non-secret provider dependency check."""
    flags = _provider_flags()
    backend_reachable: str | bool = "not_configured"
    api_base = os.environ.get("SAKHIE_API_BASE_URL", "").strip().rstrip("/")
    if api_base:
        try:
            async with httpx.AsyncClient(timeout=3) as client:
                r = await client.get(f"{api_base}/health")
                backend_reachable = r.status_code == 200
        except Exception:
            backend_reachable = False
    return {
        "service": "sakhie-agent-brain",
        "flags": flags,
        "sakhie_api_reachable": backend_reachable,
        "note": "Voqalize get_session_health measures session joins, not process health.",
    }


@app.websocket("/brain")
async def brain_inbound_ws(websocket: WebSocket):
    """Authenticated inbound Voqalize WebSocket route.

    Always verifies Voqalize session tokens (allow_unverified=False).
    Expects ?session_id=<id> and Authorization: Bearer <token> (or ?token=<jwt>).
    """
    session_id = websocket.query_params.get("session_id", "").strip()
    auth_header = websocket.headers.get("authorization", "").strip()
    token = ""
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
    elif websocket.query_params.get("token"):
        token = websocket.query_params.get("token", "").strip()

    if not session_id or not token:
        await websocket.close(code=1008, reason="Missing session_id or Voqalize session token")
        return

    expected_agent = os.environ.get("VOQALIZE_AGENT_ID", "").strip() or None
    await websocket.accept()
    channel = FastAPIWebSocketChannel(websocket)
    try:
        await run_session(
            channel,
            brain=SakhieBrain,
            session_id=session_id,
            token=token,
            expect_agent=expected_agent,
            allow_unverified=False,
        )
    except WebSocketDisconnect:
        print(f"[brain] inbound_ws disconnected session_id={session_id}", flush=True)
    except Exception as exc:
        print(f"[brain] inbound_ws error session_id={session_id}: {type(exc).__name__}", flush=True)
        try:
            await websocket.close(code=1011, reason="Internal brain error")
        except Exception:
            pass
