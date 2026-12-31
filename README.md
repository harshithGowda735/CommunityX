# Sakhie

Sakhie is a care-first, voice-first Android companion for elderly mothers, paired with a consent-authorized family dashboard for her son or daughter.

> **A little presence, even when family is away.**

## Implemented Gates

- **Gate 0 — Core Voice Pipeline**: Native Android (`com.voqalize:voqalize-android:0.1.0-beta.1`), self-hosted Voqalize Cortex Brain (`voqalize-agent-sdk==0.18.0`, voice `aurivox-1/rohan`), FastAPI session minter, PostgreSQL 16, and Redis 7. Verified live on physical Android device (`10BE7C2JB4000E3`).
- **Gate 2 — Family Dashboard & Son/Daughter-Controlled Care**: Next.js family dashboard with **Son / Daughter** auth, passwordless **QR code mother pairing**, personalized child caller name (spoken on mother's calls instead of "Sakhie"), live reminder completion ring & bar graph, son/daughter-only reminder CRUD, mother verbal acknowledgement, consent-gated conversations, safety centre, and SSE live updates.
- **Gate 3 — Long-Term Memory & UI/UX**: Mother-owned persistent memory (`memories`, `memory_events`) with duplicate/contradiction detection, explicit confirmation, versioned corrections, contextual recall, `memory_sharing` ON by default, warm ivory redesigned single-screen mother Android app, and read-only `/dashboard/memories` insights page.
- **Gate 4 — Everyday Assistance, Music Playback & Safe Actions**: Typed action execution (`action_executions`), Groq multilingual LLM tool router (`openai/gpt-oss-20b`), Voqalize `audira-multi` STT (English, Kannada, Hindi, and natural code-switching), server-side YouTube `video_id` resolution for direct `vnd.youtube:<id>` autoplay, auto-stop of previous playback rows, and live action history on `/dashboard/activity`. *(Family messaging / voice notes intentionally excluded.)*
- **Gate 4A — Sakhie Everywhere & Temple Travel Assistance**:
  - **Android Action Gateway** (`app.open`, `media.*`, `android.navigation_back`, `android.scroll`, `accessibility.click`, `travel.open_uber`) with strict backend allowlists.
  - **Floating Sakhie bubble** (`FloatingBubbleService`) over YouTube & other apps, **Quick Settings tile** (*"Talk to Sakhie"*), and restricted opt-in **AccessibilityService** (no covert monitoring, no OTP/PIN/password access).
  - **Temple Travel Assistance & Manual Uber Fare Handoff** (`services/api/travel_router.py`, migrations `0006_temple_travel` & `0007_manual_fare_handoff`): full state machine (`DESTINATION_REQUIRED` → `LOCATION_RESOLUTION` → `UBER_HANDOFF_WAITING_FARE` → `AWAITING_CONFIRMATION` → `UBER_HANDOFF_BOOKING` → `USER_REPORTED_BOOKED` / `USER_REPORTED_CANCELLED` / `CANCELLED` / `FAILED`). Manual fare handoff works **without Uber API credentials** (persists `source="user_reported"` provenance and never marks self-reported bookings as provider-verified `BOOKED`). Automatic fare retrieval activates optionally when `UBER_SERVER_TOKEN` is configured.
- **Gate 4B — Scam Protection, Deep Voqalize, Cross-App Safety, Reliable Reminders & Calling Foundation** ([docs/gate4b-implementation.md](docs/gate4b-implementation.md)):
  - Deterministic + optional Groq scam engine (`safety_engine.py`, `safety_router.py`, migration `0008_gate4b_safety_and_calling`) with OTP/account redaction, APK attachment honesty, structured follow-up conversation engine, and live SSE Safety Centre updates.
  - Deep Voqalize integration (`brain.py` v`0.8.0`): `AckConfig`, `IdleConfig` / `on_user_idle`, `on_finalize`, `on_session_end`, `on_error`, and streaming urgent safety warnings.
  - Opt-in Android `NotificationListenerService` (`SakhieNotificationListener.kt`, zero `READ_SMS`/`RECEIVE_SMS`), on-device redaction & pre-filtering.
  - Safe PhonePe & Google Pay launch allowlist with hard financial-package accessibility denylist in backend & Android.
  - Reliable local reminders (`ReminderScheduler`, `ReminderAlarmReceiver`, `ReminderActionReceiver`, `ReminderBootReceiver`) separating delivery from acknowledgement.
  - Provider-independent `TelephonyProvider` & `SimulatedTelephonyProvider` foundation (`calling_router.py`) enforcing mother calling consent, quiet hours, opt-out, retry limits, and webhook idempotency (real PSTN calls disabled).

## Repository Layout

- `apps/mother-android/`: Kotlin + Jetpack Compose + Material 3 mother app
- `apps/family-web/`: Next.js + TypeScript + Tailwind family dashboard
- `services/api/`: FastAPI backend, SQLAlchemy 2 models, Alembic migrations (`0001`–`0008`)
- `services/agent-brain/`: Self-hosted Voqalize Cortex Brain + Groq multilingual LLM router
- `infrastructure/`: PostgreSQL 16 and Redis 7 Docker Compose
- `docs/`: [status](docs/status.md), [API](docs/api.md), [memory](docs/memory.md), [actions](docs/actions.md), [reminders](docs/reminders.md), [consent & auth](docs/consent-and-auth.md), [Gate 4A](docs/gate4a-sakhie-everywhere.md), [Voqalize](docs/integrations/voqalize.md)

## Environment Variables (`.env`)

Copy `.env.example` to `.env` and fill in your local secrets (never commit `.env`):

```env
VOQALIZE_AGENT_ID=
VOQALIZE_SECRET_KEY=
VOQALIZE_AGENT_SECRET=
VOQALIZE_CORTEX_URL=
DATABASE_URL=postgresql+psycopg://sakhie:sakhie@127.0.0.1:5433/sakhie
REDIS_URL=redis://127.0.0.1:6379/0
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-20b
UBER_SERVER_TOKEN=
```

*(Optional: `UBER_SERVER_TOKEN` enables official Uber Price Estimates API; without it, Sakhie uses the official Uber deep-link handoff and never fabricates fares.)*

## Run Locally

```powershell
# 1. Start PostgreSQL (5433) and Redis (6379)
$env:POSTGRES_HOST_PORT = "5433"
$env:REDIS_HOST_PORT = "6379"
docker compose -f infrastructure/docker-compose.yml up -d

# 2. Apply database migrations
cd services/api
$env:DATABASE_URL = "postgresql+psycopg://sakhie:sakhie@127.0.0.1:5433/sakhie"
..\..\.venv\Scripts\alembic.exe upgrade head

# 3. Run FastAPI backend (port 8001)
$env:REDIS_URL = "redis://127.0.0.1:6379/0"
..\..\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001

# 4. Run Voqalize Cortex Agent Brain (new terminal)
cd services/agent-brain
..\..\.venv\Scripts\python.exe run_brain.py

# 5. Run Family Dashboard (new terminal)
cd apps/family-web
npm install
npm run dev
```

## Build Android APK

```powershell
.\.gradle-runtime\gradle-8.11.1\bin\gradle.bat `
  -p apps/mother-android :app:assembleDebug -PSAKHIE_API_BASE_URL=http://127.0.0.1:8001
```

## Tests

```powershell
cd services/api
..\..\.venv\Scripts\python.exe -m pytest -v

cd ../agent-brain
..\..\.venv\Scripts\python.exe -m pytest -v

cd ../../apps/family-web
npm run lint
npm run build
```

## Documentation

- [docs/status.md](docs/status.md)
- [docs/api.md](docs/api.md)
- [docs/memory.md](docs/memory.md)
- [docs/actions.md](docs/actions.md)
- [docs/gate4a-sakhie-everywhere.md](docs/gate4a-sakhie-everywhere.md)
- [docs/reminders.md](docs/reminders.md)
- [docs/consent-and-auth.md](docs/consent-and-auth.md)
- [docs/integrations/voqalize.md](docs/integrations/voqalize.md)
