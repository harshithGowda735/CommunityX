# Gate 0 status

Evidence-based status: **complete (all Gate 0 acceptance criteria verified)**. Gate 1 has **not** started.

## Implemented

- Monorepo foundation in `C:\Users\harsh\Desktop\oscode` (`apps/mother-android`, `apps/family-web`, `services/api`, `services/agent-brain`, `infrastructure`)
- PostgreSQL 16 + Redis 7 Docker Compose config (`infrastructure/docker-compose.yml`) with configurable `POSTGRES_HOST_PORT` and `REDIS_HOST_PORT`
- Alembic migration `0001_gate0` (`services/api/alembic/versions/0001_gate0_foundation.py`); fixed `services/api/alembic/env.py` to add `services/api` to `sys.path`
- FastAPI `/api/v1/health` independently checks both PostgreSQL (`SELECT 1`) and Redis (`PING`)
- FastAPI `/api/v1/voice/start` relays `sessions.connect` using server-side `.env` credentials only, configured with `tts.voice: "aurivox-1/rohan"`, `tts.language: "en-IN"`, `stt.languageTag: "en-IN"`, and `stt.patience: 7`
- Self-hosted Voqalize Cortex Brain (`services/agent-brain/brain.py`, `run_brain.py`) pinned to `voqalize-agent-sdk==0.18.0`, configured in `on_session_start` with `aurivox-1/rohan` (`en-IN`, `patience=7`) and calm greeting phrasing
- Native Android app (`apps/mother-android`) using `com.voqalize:voqalize-android:0.1.0-beta.1` with:
  - Runtime `RECORD_AUDIO` permission request
  - `import org.json.JSONObject` restored in `MainActivity.kt`
  - `voiceClient.connect(...)` and `voiceClient.disconnect()` dispatched on `Dispatchers.Main` (fixes main-thread looper crash)
  - **End Call** button invoking `voiceClient.disconnect()`
  - Lifecycle-aware `lifecycleScope` and `voiceClient.release()` in `onDestroy()`
- `.gitignore` excludes `apps/mother-android/build/`, `apps/mother-android/app/build/`, `apps/mother-android/.kotlin/`, and `*.hprof`

## Automated tests passed

- **FastAPI tests** (`services/api`): `python -m pytest -v` → **4 passed** (`test_health`, `test_versioned_health_checks_redis_independently`, `test_versioned_health_reports_redis_unhealthy_on_error`, `test_start_voice_requires_credentials`)
- **Agent Brain conformance test** (`services/agent-brain`): `python -m pytest -v` → **1 passed** (`test_brain_greeting`)
- **Next.js production build** (`apps/family-web`): `npm run build` → **passed** (14/14 static routes prerendered, TypeScript passed)
- **Android debug build** (`apps/mother-android`): `:app:assembleDebug -PSAKHIE_API_BASE_URL=http://127.0.0.1:8001` → **`BUILD SUCCESSFUL`** (37 actionable tasks)

## Live integration verified

- **PostgreSQL 16** (`infrastructure-postgres-1`, `127.0.0.1:5433/sakhie`):
  - `alembic upgrade head` exited `0`, revision `0001_gate0 (head)`
  - Verified tables (8 rows): `alembic_version`, `audit_events`, `consent_preferences`, `conversation_metadata`, `devices`, `family_relationships`, `users`, `voice_sessions`
  - Unrelated container `sakhie-db` on port `5432` was left untouched
- **Redis 7.4.12** (`infrastructure-redis-1`, `127.0.0.1:6379/0`):
  - `docker exec infrastructure-redis-1 redis-cli ping` → `PONG`
  - Python `redis.Redis.from_url(...).ping()` → `True`
- **FastAPI `/api/v1/health`** (`127.0.0.1:8001`, leaving unrelated `sakhie-backend` on port `8000` untouched):
  - HTTP `200`: `{"api": "healthy", "database": "healthy", "redis": "healthy", "agent_brain": "not_checked"}`
- **FastAPI `/api/v1/voice/start`** live session minting with `aurivox-1/rohan`:
  - HTTP `200`, `session_id: 3d3cfda1-e7d3-435b-a903-8bcd67f3d722`
- **Voqalize live agent verification** (MCP `get_agent`, org slug `vId-fqut`, agent `06b3106e-0afb-7ee4-8000-072a60f60d3d`):
  - `stage: embedded`, `getting_started.done: true`
  - `first_live_session_at: 2026-12-28T12:24:45.736040+00:00`
  - `brain_verified_at: 2026-12-28T12:31:34.042945+00:00`
  - `last_session_at: 2026-12-28T12:31:34.042945+00:00`
  - `defaults.character: "rohan"`, `languages: ["en-IN", "kn", "hi", "en"]`, `updated_by: "call"`

## Physical-device verified

- **Device**: `10BE7C2JB4000E3` (model `I2302`, product `I2302T`) over USB (`adb reverse tcp:8001 tcp:8001`)
- **APK install & launch**: `Success`, no `FATAL EXCEPTION`
- **Live voice session (`10eed841-5f9c-4424-b159-e5a42f10d3ee`)**:
  - Brain opened session at `2026-12-28 18:01:11.958 +05:30`
  - User confirmed warm male voice audio (**Rohan**, `aurivox-1/rohan`) on device
  - Brain closed session cleanly at `2026-12-28 18:01:34.046 +05:30`

## Remaining items

- **None for Gate 0.** Gate 1 has not been started.
