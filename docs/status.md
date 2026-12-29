# Gate 0 & Gate 2 Status

## Gate 0 — Complete (Verified)
- PostgreSQL 16 (`127.0.0.1:5433`), Redis 7.4.12 (`127.0.0.1:6379`), FastAPI (`127.0.0.1:8001`), Voqalize Cortex Brain (`aurivox-1/rohan`, `en-IN`, `patience: 7`).
- Live physical-device verification on Android device `10BE7C2JB4000E3` (`I2302`): warm male voice confirmed, session `10eed841-5f9c-4424-b159-e5a42f10d3ee` opened and closed cleanly.
- Voqalize agent `06b3106e-0afb-7ee4-8000-072a60f60d3d`: `stage: embedded`, `getting_started.done: true`.

## Gate 2 — Complete (Automated + Live API + Physical iQOO Verified)
- **Database migrations**: `0002_gate2` and `0003_qr_pairing (head)` applied cleanly on PostgreSQL `5433` (15 tables total including `pairing_codes`).
- **Backend APIs** (`services/api/gate2_router.py`): Auth (`scrypt` + hashed opaque sessions), **Son / Daughter** roles, profile update (`PATCH /api/v1/auth/me`), one-time passwordless QR pairing (`POST /api/v1/families/pairing-code` & `POST /api/v1/families/pair-by-qr`), caregiver lookup (`GET /api/v1/mothers/{id}/caregiver`), son/daughter-controlled reminders CRUD + pause/resume/cancel, idempotent structured voice events, dashboard summary, paginated activity, consent-gated conversations, safety centre with simulation labels & resolution, audit events, and SSE live stream (`/api/v1/events/stream`).
- **Brain integration** (`services/agent-brain/brain.py`): Speaks the paired **son or daughter's name** instead of "Sakhie", fetches due reminders, emits `reminder.delivered` on greeting, and handles explicit `reminder.acknowledged`, `reminder.not_completed`, `reminder.repeat_requested`, and `reminder.unable_to_complete` events.
- **Family Dashboard** (`apps/family-web`): Warm ivory, botanical green, and honey-gold responsive UI with **Son / Daughter** auth options, sticky compact sidebar, personalized greeting, live reminder completion ring & bar graph, real scannable QR code (`qrcode.react`), SSE live updates with polling fallback, and zero hardcoded demo data.
- **Android app** (`apps/mother-android`): ML Kit QR scanner (`play-services-code-scanner:16.1.0`) for passwordless onboarding, dynamic **"Talk to `<Name>`"** button, and **zero** reminder-management controls.

## Automated Tests & Builds
- FastAPI (`services/api`): `python -m pytest -v` → **6 passed, 0 failed** (`test_app.py` + `test_gate2.py` including daughter QR pairing, replay rejection, and profile rename).
- Agent Brain (`services/agent-brain`): `python -m pytest -v` → **2 passed, 0 failed** (`test_brain_greeting` + `test_classify_reminder_response`).
- Next.js (`apps/family-web`): `npm run lint` → **0 errors, 0 warnings**; `npm run build` → **passed** (14/14 routes).
- Android APK (`apps/mother-android`): `:app:assembleDebug` → **`BUILD SUCCESSFUL`** (37 tasks).

## Live Physical-Device Verification (Flow 1 + Flow 2)
- **Device**: iQOO `10BE7C2JB4000E3` (`I2302`) over USB (`adb reverse tcp:8001 tcp:8001`).
- **Flow 1 (Live API + SSE)**: Verified health (`api/database/redis: healthy`), son/mother registration, pairing, son reminder create (`201`), mother create denied (`403`), consent transcript redaction (`OFF` → `null`, `ON` → visible), safety alert create/resolve, and live SSE events (`connected`, `reminder.created`, `conversation.turn`, `consent.updated`).
- **Flow 2 (Physical iQOO QR Pairing + Spoken Reminder + Verbal Acknowledgement)**:
  - `2026-12-29 15:10:48 UTC` — `family.pairing_accepted`: `Amma's phone paired with Harshith via QR code.` (`7b2f308f-555b-48e9-b0d1-d54679fb3438`)
  - `2026-12-29 15:54:07 UTC` — `reminder.created`: `have ur food` scheduled by `Harshith` (`d5ca8c76-2d16-44ee-84d0-5cea36189d08`)
  - `2026-12-29 21:30:42 IST` — Voqalize Brain opened session `ddfb8c70-f8b1-4bc7-ae38-e9640ad34f5b`
  - `2026-12-29 16:00:43 UTC` — `reminder.delivered`: `Delivered at session greeting on behalf of Harshith` (`delivery_attempts=1`)
  - `2026-12-29 16:01:04 UTC` — `reminder.acknowledged`: `Mother said: Done. Done.`
  - `2026-12-29 21:31:22 IST` — Voqalize Brain closed session `ddfb8c70-f8b1-4bc7-ae38-e9640ad34f5b`
  - Final PostgreSQL state: `status=acknowledged`, `delivery_attempts=1`.

## Documentation
- [docs/api.md](api.md)
- [docs/reminders.md](reminders.md)
- [docs/consent-and-auth.md](consent-and-auth.md)
- [docs/integrations/voqalize.md](integrations/voqalize.md)

## Known Operational Note
- For multi-mother deployments, the Brain currently uses a single configured `SAKHIE_BRAIN_TOKEN` (bound to the active test mother `7b2f308f-555b-48e9-b0d1-d54679fb3438` during local testing). Production scaling should swap this for a scoped service credential.
- Gate 3 has **not** been started.
