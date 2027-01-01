# Sakhie Agent Brain — Render Free Deployment Guide

This guide deploys **only** `services/agent-brain` (Sakhie's authenticated inbound Voqalize WebSocket Brain server) as a **Render Free Docker Web Service**.

## 1. Blocker Fixed Before Deployment
- `server.py` and `run_brain.py` previously called `Path(__file__).resolve().parents[2] / ".env"`, which throws **`IndexError: 2`** inside Docker (`WORKDIR /app`). Fixed to check `len(parents) > 2` and fall back to `load_dotenv()`.

## 2. External Dependency Audit (Important!)
Deploying Agent Brain on Render does **NOT** deploy FastAPI, PostgreSQL, or Redis.

| Dependency | Why Required | Currently Hosted Externally? | Laptop Dependency When Laptop Is Off |
|---|---|---|---|
| **Voqalize Agent (`VOQALIZE_AGENT_ID`)** | Token verification & WebRTC runtime | **Yes** (Voqalize Cloud) | None |
| **Groq API (`GROQ_API_KEY`)** | Multilingual intent routing (`openai/gpt-oss-20b`) | **Yes** (Groq Cloud) | None |
| **FastAPI Backend (`SAKHIE_API_BASE_URL`)** | Reminders, memories, live conversation turns, safety alerts, Uber handoff, device actions | **No** (currently local `127.0.0.1:8001`) | **Must be deployed separately** with public HTTPS URL for full features; Brain can still greet & chat without it |
| **PostgreSQL 16** | Persistence behind FastAPI | **No** (local Docker `5433`) | Required by FastAPI backend, **not** directly by Brain |
| **Redis 7 (`REDIS_URL`)** | Shared session state across reconnects/instances | **No** (local Docker `6379`) | Optional; keep `SAKHIE_ENABLE_REDIAL=false` until an external Redis URL is provided |
| **Brain Auth Token (`SAKHIE_BRAIN_TOKEN`)** | Bearer token for Brain → FastAPI calls | Generated per backend | Must match a valid session/token on the public FastAPI backend |

## 3. Deploy via Render Blueprint (`render.yaml`)
1. Open [Render Dashboard](https://dashboard.render.com/) → **New** → **Blueprint** (or **Web Service** → **Docker**).
2. Connect repository **`harshithGowda735/CommunityX`**, branch **`main`**.
3. Render reads root [`render.yaml`](../render.yaml):
   - **Service**: `sakhie-agent-brain`
   - **Runtime**: `docker` (`rootDir: services/agent-brain`, `dockerfilePath: ./Dockerfile`)
   - **Plan**: `free`
   - **Health check path**: `/health/ready`
4. Enter these secrets manually in Render → **Environment** (never commit them):
   - `VOQALIZE_AGENT_ID`
   - `GROQ_API_KEY`
   - `SAKHIE_API_BASE_URL` *(public HTTPS FastAPI URL when deployed)*
   - `SAKHIE_BRAIN_TOKEN` *(valid token for that FastAPI backend)*
   - `REDIS_URL` *(optional — leave blank and keep `SAKHIE_ENABLE_REDIAL=false` if unused)*
5. Click **Deploy**. Render generates a public TLS domain: `https://<your-service>.onrender.com`.

## 4. Verify & Connect Voqalize
1. **Readiness check**:
   ```bash
   curl https://<your-service>.onrender.com/health/ready
   ```
   Expected: `HTTP 200` with `{"status":"ready","missing_required_config":[],...}` (never exposes secrets).
2. **Providers check**:
   ```bash
   curl https://<your-service>.onrender.com/health/providers
   ```
3. **Register inbound Brain URL in Voqalize**:
   In Voqalize Dashboard (`Sakhie Companion`), set `brain_url` to:
   ```text
   wss://<your-service>.onrender.com/brain
   ```
4. **Verify auth rejection**:
   Connecting to `wss://<your-service>.onrender.com/brain` without `?session_id=` and Bearer token must close with WebSocket code **`1008`**.

## 5. Render Free-Tier Limitations
- Services **spin down after inactivity** — the first voice call after idle time may experience a cold-start delay.
- Do **not** add artificial keep-alive pings to bypass free-tier sleep.
- Local filesystem storage is ephemeral (Brain stores no files locally).
- Always-on availability requires a paid tier.

## 6. Troubleshooting
- **`503` on `/health/ready`**: check `missing_required_config` (`VOQALIZE_AGENT_ID` or `GROQ_API_KEY`) or `redis_healthy: false`.
- **Voice works but reminders/actions/conversations don't persist**: verify `SAKHIE_API_BASE_URL` and `SAKHIE_BRAIN_TOKEN` point to a publicly reachable FastAPI backend (not `127.0.0.1:8001`).
- **`1008` close on `/brain`**: Voqalize did not send `session_id` or Bearer token, or `VOQALIZE_AGENT_ID` mismatch.
- **`1013` close on `/brain`**: duplicate concurrent WebSocket for the same `session_id` (expected safeguard).
