# Sakhie Release Status (Gate 0, Gate 2, Gate 3, Gate 4 & Gate 4A)

## Gate 0 — Complete (Verified)
- PostgreSQL 16 (`127.0.0.1:5433`), Redis 7.4.12 (`127.0.0.1:6379`), FastAPI (`127.0.0.1:8001`), Voqalize Cortex Brain (`aurivox-1/rohan`, `audira-multi`, `patience: 7`).

## Gate 2 — Complete (Verified on Physical iQOO)
- Passwordless QR pairing, Son/Daughter roles, personalized caller name, son-controlled reminders, consent-gated conversations, safety centre, SSE live updates.

## Gate 3 — Complete (Verified on Physical iQOO)
- Long-term memory (`0004_gate3_memory`), duplicate/contradiction detection, `memory_sharing` ON by default, redesigned single-screen warm ivory mother Android app (white circle text), read-only `/dashboard/memories`.

## Gate 4 — Complete (Automated + Direct YouTube Autoplay Verified on iQOO)
- Typed action execution (`0005_gate4_actions`), server-side YouTube `video_id` resolution, direct `vnd.youtube:<id>` autoplay, auto-stop previous playback rows, Groq multilingual tool router (`openai/gpt-oss-20b`), `audira-multi` STT. Family messaging explicitly excluded.

## Gate 4A — Sakhie Everywhere & Manual Uber Fare Handoff (Implemented & Automated-Tested; Physical Verification Pending)
- **Android Action Gateway** (`apps/mother-android/app/src/main/java/com/sakhie/mother/actions/`):
  - `AndroidActionModels.kt`, `AppLaunchAction.kt` (allowlisted safe apps: YouTube, WhatsApp, Spotify, YouTube Music, Settings, Clock, Camera), `MediaAction.kt` (`play`, `pause`, `stop`, `next`, `previous`, `volume_set`), `AndroidActionGateway.kt` (includes `travel.open_uber` with safe browser fallback and pending travel persistence).
- **Restricted Opt-in AccessibilityService**: `SakhieAccessibilityService.kt` + `res/xml/accessibility_service_config.xml` (explicit opt-in only; tracks only foreground package name; performs `back`, `scroll`, and non-password `click`; zero covert monitoring, zero OTP/PIN/password capture; never clicks Uber booking/payment controls).
- **Physical Activation**: `SakhieQuickSettingsTile.kt` (`TileService` Quick Settings tile *"Talk to Sakhie"*).
- **Floating Bubble**: `FloatingBubbleService.kt` (draggable overlay over YouTube and other apps; no covert always-listening mic).
- **Backend Allowlist & Travel State Machine**: Extended `services/api/actions_router.py` and `services/api/travel_router.py` with migration `0007_manual_fare_handoff` supporting manual Uber fare handoff (`UBER_HANDOFF_WAITING_FARE`, `user_reported` provenance, `UBER_HANDOFF_BOOKING`, `USER_REPORTED_BOOKED`, `USER_REPORTED_CANCELLED`, `booking_verified_by_provider=false`, single-use confirmations, 15-minute expiration, `GET /api/v1/travel/active`). Works without Uber API credentials; automatic fare retrieval remains optional behind `UBER_SERVER_TOKEN`.
- **Brain v`0.7.0` & Groq Router**: Extended `services/agent-brain/brain.py` and `llm_router.py` with `travel.report_fare`, `travel.report_outcome`, EN/KN/HI/Kanglish/Hinglish fare reporting, confirmation, cancellation, and outcome classification.
- **Android Return Lifecycle**: `MainActivity.onResume()` detects return from Uber and shows a gentle banner without auto-activating the microphone.

## Automated Verification Results
- Database migration (`services/api` on live PostgreSQL `5433`): `alembic upgrade head` → **`0007_manual_fare_handoff (head)`**.
- FastAPI (`services/api`): `python -m pytest -v` → **12 passed, 0 failed** (including `test_gate2.py`, `test_gate3_memory.py`, `test_gate4_actions.py`, `test_travel_state_machine.py`, `test_manual_fare_handoff.py`).
- Agent Brain (`services/agent-brain`): `python -m pytest -v` → **7 passed, 0 failed**.
- Next.js (`apps/family-web`): `npm run lint` → **0 errors, 0 warnings**; `npm run build` → **passed (15/15 static routes)**.
- Android APK (`apps/mother-android`): `:app:assembleDebug` → **`BUILD SUCCESSFUL in 1m 52s`**.

## Pending Physical-Device Checks
- Connect iQOO `10BE7C2JB4000E3` via USB to install the Gate 4A APK, enable AccessibilityService & Quick Settings tile, and run live cross-app verification (YouTube, WhatsApp, Camera, volume, back/scroll, unsupported actions) plus the manual Uber fare handoff flow (handoff → return → verbal fare → NO cancel & YES reopen → user-reported outcome).

## Documentation
- [docs/gate4a-sakhie-everywhere.md](gate4a-sakhie-everywhere.md)
- [docs/actions.md](actions.md)
- [docs/memory.md](memory.md)
- [docs/api.md](api.md)
- [docs/reminders.md](reminders.md)
- [docs/consent-and-auth.md](consent-and-auth.md)
