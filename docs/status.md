# Sakhie Release Status (Gate 0, Gate 2, Gate 3 & Gate 4)

## Gate 0 — Complete (Verified)
- PostgreSQL 16 (`127.0.0.1:5433`), Redis 7.4.12 (`127.0.0.1:6379`), FastAPI (`127.0.0.1:8001`), Voqalize Cortex Brain (`aurivox-1/rohan`, `en-IN`, `patience: 7`).
- Live physical-device verification on iQOO `10BE7C2JB4000E3` (`I2302`).

## Gate 2 — Complete (Automated + Live API + Physical iQOO Verified)
- Migrations `0002_gate2` and `0003_qr_pairing` applied.
- Passwordless QR pairing, Son/Daughter roles, personalized child caller name, son-controlled reminders, consent-gated conversations, safety centre, SSE live updates, and physical iQOO reminder delivery & verbal acknowledgement verified.

## Gate 3 — Complete (Automated + Built + Verified on iQOO)
- Migration `0004_gate3_memory` applied (`memories`, `memory_events`).
- Mother-owned memory APIs with duplicate/contradiction detection, explicit confirmation, and `memory_sharing` ON by default.
- Redesigned single-screen warm ivory mother Android app (no bottom nav tabs, bright white circle button text) and read-only `/dashboard/memories` insights page.

## Gate 4 — Implemented & Automated-Tested (Messaging Excluded per Scope Update)
- **Scope**: Everyday voice assistance (English, Kannada, Hindi), music/devotional playback via supported Android device APIs, typed action execution contract, and dashboard action history. **Family messaging / voice notes explicitly excluded.**
- **Migration**: `0005_gate4_actions (head)` applied on PostgreSQL `5433` (**18 tables** total).
- **Backend**: `services/api/actions_router.py` (`propose`, `confirm`, `status`, `pending`, `list`) with strict authorization, consequential confirmation enforcement, idempotency, and audit logging.
- **Agent Brain (`v0.4.0`)**: `services/agent-brain/intents.py` + `brain.py` structured EN/KN/HI intent handling (`music.play`, `music.pause`, `music.stop`, `family.call_request`, `assistant.help`, plus clarification on ambiguous music requests). Never claims playback succeeded before Android confirms.
- **Android**: `PlaybackExecutor.kt` using `MediaStore.INTENT_ACTION_MEDIA_PLAY_FROM_SEARCH` & `AudioManager` media keys, honest status reporting, compact playback status card with **Stop** button on the single voice-first Home screen.
- **Dashboard**: `/dashboard/activity` displays real consent-gated device & voice actions (`GET /api/v1/actions`) with status badges.

## Automated Tests & Builds
- FastAPI (`services/api`): `python -m pytest -v` → **8 passed, 0 failed**.
- Agent Brain (`services/agent-brain`): `python -m pytest -v` → **4 passed, 0 failed**.
- Next.js (`apps/family-web`): `npm run lint` → **0 errors, 0 warnings**; `npm run build` → **passed (15/15 static routes)**.
- Android APK (`apps/mother-android`): `:app:assembleDebug` → **`BUILD SUCCESSFUL`** (37 tasks); installed on iQOO `10BE7C2JB4000E3` (`PID 29808`, no crashes).

## Documentation
- [docs/api.md](api.md)
- [docs/memory.md](memory.md)
- [docs/actions.md](actions.md)
- [docs/reminders.md](reminders.md)
- [docs/consent-and-auth.md](consent-and-auth.md)
- [docs/integrations/voqalize.md](integrations/voqalize.md)
