# Sakhie Gate 5 — Production Brain Deployment & Voice Reliability

Baseline commit: `7bb09d2b643f1a5732a02419096f2f91bec7079e` (`main`).

## Audit Summary
- **Brain inbound server**: `services/agent-brain/server.py` wraps the existing `SakhieBrain` (zero duplication) via `voqalize.sdk.run_session(..., allow_unverified=False)`.
- **Duplicate session guard**: `_active_sessions` set guarded by `asyncio.Lock` rejects concurrent duplicate connections for the same `session_id` with WebSocket close code `1013`.
- **Auth enforcement**: Missing `session_id` or bearer/token rejected with close code `1008`; tokens and raw sensitive content are never logged.
- **Structured logs**: Non-secret single-line JSON events (`ws_auth_rejected`, `ws_duplicate_rejected`, `ws_connected`, `ws_session_completed`, `ws_disconnected`, `ws_error`) including duration seconds.
- **Health endpoints**:
  - `GET /health` — compact process status + `active_sessions`.
  - `GET /health/live` — liveness (`200`).
  - `GET /health/ready` — readiness (`200` when `VOQALIZE_AGENT_ID`, `GROQ_API_KEY`, and configured Redis are healthy; `503` otherwise; never leaks secrets).
  - `GET /health/providers` — non-secret dependency flags + optional FastAPI `/health` reachability.
  - *Note*: Voqalize's own `get_session_health` measures session joins, not process health.

## Root Causes Diagnosed for ~20-Second Call Termination
1. Zero `session.end()` calls exist in `SakhieBrain` (not an intentional hang-up).
2. Prior missing `try/except/finally` around `on_user_message` risked leaving a turn stalled after `SpeechStart()` without `SpeechEnd()` — fixed (guaranteed single `SpeechStart`/`SpeechEnd`).
3. Prior `IdleConfig(timeout_ms=15000)` fired at 15 seconds — tuned to `45000 ms`.
4. Laptop-bound outbound `run_brain.py` dropped calls whenever the dev laptop slept or disconnected — replaced by Railway-ready inbound `server.py`.
5. Foreground YouTube audio focus on iQOO/OriginOS suspended the background call ~22s after launching YouTube — mitigated with transient `AUDIOFOCUS_GAIN` stop & `resetStaleVoiceSession(...)`.
6. Missing standalone deps (`httpx`, `fastapi`, `uvicorn[standard]`, `redis`) — pinned in `services/agent-brain/requirements.txt`.

## Railway Deployment Steps (Requires Your Account Access)
`railway` CLI is not installed in this environment, so deploy directly from the Railway dashboard:

1. **Create a Railway project** → *Deploy from GitHub repo* → select `harshithGowda735/CommunityX` (`main`).
2. **Set Root Directory** to `services/agent-brain` (Railway will automatically pick up `Dockerfile` and `railway.json`).
3. **Add Environment Variables** in Railway → *Variables* (never commit secrets):
   ```env
   VOQALIZE_AGENT_ID=<your-agent-id>
   GROQ_API_KEY=<your-groq-key>
   GROQ_MODEL=openai/gpt-oss-20b
   SAKHIE_API_BASE_URL=<your-public-fastapi-url>
   SAKHIE_BRAIN_TOKEN=<long-lived-mother-or-brain-token>
   # Optional (required only if enabling redial):
   REDIS_URL=<railway-redis-url>
   SAKHIE_ENABLE_REDIAL=false
   ```
4. **Generate public domain** in Railway → *Settings* → *Networking* (provides TLS `https://<domain>` and `wss://<domain>/brain`).
5. **Verify health**: `GET https://<domain>/health/ready` → `200 {"status":"ready",...}`.
6. **Register inbound Brain URL** in Voqalize Dashboard (`Sakhie Companion`): set `brain_url` to `wss://<domain>/brain` (authenticated mode).
7. **Keep `SAKHIE_ENABLE_REDIAL=false`** until Railway Redis is attached and `REDIS_URL` is verified healthy.

## External-Network & 2-Minute Live Verification Checklist (Pending Deployment)
- [ ] Switch off / sleep developer laptop.
- [ ] Verify `GET https://<domain>/health/ready` returns `200`.
- [ ] Verify unauthenticated `wss://<domain>/brain` closes with code `1008`.
- [ ] Verify live iQOO (`10BE7C2JB4000E3`) on mobile data connects and runs:
  - [ ] Kannada conversation
  - [ ] Hindi conversation
  - [ ] English conversation
  - [ ] Interruption & turn-taking
  - [ ] Continuous **2+ minute** live conversation without unexplained disconnect
- [ ] Record actual session ID, duration, and close reason.

## Status
- **Implemented & automated-tested**: Inbound `/brain` route, duplicate-session guard, structured logging, health endpoints, Dockerfile, `railway.json`, `SessionStateStore`, reliability fixes.
- **Pending user action**: Connect GitHub repo to Railway, configure secrets, register `wss://<domain>/brain` in Voqalize, and execute the external-network 2-minute live iQOO test.
