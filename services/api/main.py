import os
from pathlib import Path

import httpx
import redis
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from sqlalchemy import text

from db import engine
from actions_router import router as actions_router
from calling_router import router as calling_router
from gate2_router import router as gate2_router
from memory_router import router as memory_router
from safety_router import router as safety_router
from travel_router import router as travel_router


_env_parents = Path(__file__).resolve().parents
if len(_env_parents) > 2 and (_env_parents[2] / ".env").exists():
    load_dotenv(_env_parents[2] / ".env")
else:
    load_dotenv()
app = FastAPI(title="Sakhie Voice Backend")

allowed_origins = [
    origin.strip()
    for origin in os.environ.get(
        "ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(gate2_router)
app.include_router(memory_router)
app.include_router(actions_router)
app.include_router(travel_router)
app.include_router(safety_router)
app.include_router(calling_router)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "dependencies": {
            "api": "healthy",
            "database": "not_checked",
            "redis": "not_checked",
            "agent_brain": "not_checked",
        },
    }


@app.get("/api/v1/health")
async def versioned_health():
    database_status = "healthy"
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        database_status = "unhealthy"

    redis_status = "healthy"
    try:
        redis_url = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0")
        client = redis.Redis.from_url(
            redis_url,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        if not client.ping():
            redis_status = "unhealthy"
        client.close()
    except Exception:
        redis_status = "unhealthy"

    return {
        "api": "healthy",
        "database": database_status,
        "redis": redis_status,
        "agent_brain": "not_checked",
    }


@app.post("/api/v1/voice/start")
async def start_voice(request: Request):
    agent_id = os.environ.get("VOQALIZE_AGENT_ID")
    secret_key = os.environ.get("VOQALIZE_SECRET_KEY")
    if not agent_id or not secret_key:
        raise HTTPException(
            status_code=503,
            detail="Voqalize session credentials are not configured",
        )

    body = await request.json()
    init = dict(body.get("init") or {})
    default_mother_id = os.environ.get("SAKHIE_DEFAULT_MOTHER_ID")
    if default_mother_id and not init.get("mother_id"):
        init["mother_id"] = default_mother_id
    auth_header = (request.headers.get("authorization") or "").strip()
    if auth_header.lower().startswith("bearer "):
        session_token = auth_header[7:].strip()
        if session_token:
            init["sakhie_token"] = session_token
    pref_lang = str(init.get("preferred_language") or "en-IN").strip()
    if pref_lang not in ("en-IN", "kn-IN", "hi-IN"):
        pref_lang = "en-IN"
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(
            "https://signal.voqalize.com/api/v1/sessions.connect",
            headers={
                "Authorization": f"Bearer {secret_key}",
                "Content-Type": "application/json",
            },
            json={
                "agent_id": agent_id,
                "init": init,
                "config": {
                    "tts": {
                        "voice": "aurivox-1/rohan",
                        "language": pref_lang,
                    },
                    "stt": {
                        "languageTag": pref_lang,
                        "patience": 7,
                    },
                },
            },
        )

    content = response.json()
    return JSONResponse(status_code=response.status_code, content=content)
