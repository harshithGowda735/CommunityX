# Gate 0 status

Evidence-based status: **in progress — software/infra verified, physical-device voice test pending**. Gate 1 has **not** started.

## Implemented

- Monorepo foundation in `C:\Users\harsh\Desktop\oscode` (`apps/mother-android`, `apps/family-web`, `services/api`, `services/agent-brain`, `infrastructure`)
- PostgreSQL 16 + Redis 7 Docker Compose config (`infrastructure/docker-compose.yml`) with configurable `POSTGRES_HOST_PORT` and `REDIS_HOST_PORT`
- Alembic migration `0001_gate0` (`services/api/alembic/versions/0001_gate0_foundation.py`); fixed `services/api/alembic/env.py` to add `services/api` to `sys.path`
- FastAPI `/api/v1/health` independently checks both PostgreSQL (`SELECT 1`) and Redis (`PING`)
- FastAPI `/api/v1/voice/start` relays `sessions.connect` using server-side `.env` credentials only
- Self-hosted Voqalize Cortex Brain (`services/agent-brain/brain.py`, `run_brain.py`) pinned to `voqalize-agent-sdk==0.18.0`
- Native Android app (`apps/mother-android`) using `com.voqalize:voqalize-android:0.1.0-beta.1` with:
  - Runtime `RECORD_AUDIO` permission request
  - Missing `import org.json.JSONObject` restored in `MainActivity.kt`
  - **End Call** button calling `voiceClient.disconnect()`
  - Lifecycle-aware `lifecycleScope` and `voiceClient.release()` in `onDestroy()`
- `.gitignore` updated to exclude `apps/mother-android/build/`, `apps/mother-android/app/build/`, `apps/mother-android/.kotlin/`, and `*.hprof`

## Automated tests passed

- **FastAPI tests** (`services/api`): `python -m pytest -v` → **4 passed** (`test_health`, `test_versioned_health_checks_redis_independently`, `test_versioned_health_reports_redis_unhealthy_on_error`, `test_start_voice_requires_credentials`)
- **Agent Brain conformance test** (`services/agent-brain`): `python -m pytest -v` → **1 passed** (`test_brain_greeting`)
- **Next.js production build** (`apps/family-web`): `npm run build` → **passed** (14/14 static routes prerendered, TypeScript passed)
- **Android debug build** (`apps/mother-android`): `:app:assembleDebug` → **`BUILD SUCCESSFUL`** (37 actionable tasks, APK at `apps/mother-android/app/build/outputs/apk/debug/app-debug.apk`, 32,397,981 bytes)

## Live integration verified

- **PostgreSQL 16** (`infrastructure-postgres-1`, `127.0.0.1:5433/sakhie`):
  - `alembic upgrade head` exited `0`, revision `0001_gate0 (head)`
  - Verified tables (8 rows): `alembic_version`, `audit_events`, `consent_preferences`, `conversation_metadata`, `devices`, `family_relationships`, `users`, `voice_sessions`
  - Note: existing container `sakhie-db` from an unrelated project occupies port `5432` and was left untouched
- **Redis 7.4.12** (`infrastructure-redis-1`, `127.0.0.1:6379/0`):
  - `docker exec infrastructure-redis-1 redis-cli ping` → `PONG`
  - Python `redis.Redis.from_url(...).ping()` → `True`
- **FastAPI `/api/v1/health`** against live PostgreSQL (`5433`) and Redis (`6379`):
  - HTTP `200`: `{"api": "healthy", "database": "healthy", "redis": "healthy", "agent_brain": "not_checked"}`
- **Voqalize MCP & agent status**:
  - Organization `Sakhie` (slug `vId-fqut`), Agent `Sakhie Companion` (`06b3106e-0afb-7ee4-8000-072a60f60d3d`), `type: self_hosted`, `mode: cortex`, `stage: configured`, `brain_url: wss://cortex.prod.voqalize.com`
  - `first_live_session_at: null`, `brain_verified_at: null`, `last_session_at: null`
- **FastAPI `/api/v1/voice/start`** live session minting:
  - HTTP `200`, returned keys `['ice_config', 'session_id', 'webrtc_request_params']`, session ID `8230b664-88ef-489f-971b-cb83b8777a1b`

## Physical-device verified

- **None yet** — `adb devices -l` reported no attached Android devices or emulators in this environment.

## Blocked / Pending

- **Physical Android voice test (pending)**: No device attached. Spoken greeting, spoken response, microphone permission grant on device, and live `disconnect()` termination must be verified on a physical Android device (or via Voqalize Playground while `run_brain.py` is running).
- **Live Brain verification**: `brain_verified_at` and `first_live_session_at` are still `null` on Voqalize until a real spoken session completes.
- **GitHub push (root cause identified)**: Unpushed commit `94ce2ca` accidentally included `java_pid1636.hprof` (723,563,764 bytes) and 600+ Android `build/` artifacts, causing HTTP 408 / GitHub file-size rejection. Removing those generated files from the unpushed commit history (without force-pushing or deleting files from disk) resolves the push blocker.
