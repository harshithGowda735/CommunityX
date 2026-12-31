# Sakhie Release Status (Gate 0, Gate 2, Gate 3, Gate 4 & Gate 4A)

## Gate 0 — Complete (Verified)
- PostgreSQL 16 (`127.0.0.1:5433`), Redis 7.4.12 (`127.0.0.1:6379`), FastAPI (`127.0.0.1:8001`), Voqalize Cortex Brain (`aurivox-1/rohan`, `audira-multi`, `patience: 7`).

## Gate 2 — Complete (Verified on Physical iQOO)
- Passwordless QR pairing, Son/Daughter roles, personalized caller name, son-controlled reminders, consent-gated conversations, safety centre, SSE live updates.

## Gate 3 — Complete (Verified on Physical iQOO)
- Long-term memory (`0004_gate3_memory`), duplicate/contradiction detection, `memory_sharing` ON by default, redesigned single-screen warm ivory mother Android app (white circle text), read-only `/dashboard/memories`.

## Gate 4 — Complete (Automated + Direct YouTube Autoplay Verified on iQOO)
- Typed action execution (`0005_gate4_actions`), server-side YouTube `video_id` resolution, direct `vnd.youtube:<id>` autoplay, auto-stop previous playback rows, Groq multilingual tool router (`openai/gpt-oss-20b`), `audira-multi` STT. Family messaging explicitly excluded.

## Gate 4A — Sakhie Everywhere & Manual Uber Fare Handoff (Physically Verified on iQOO `10BE7C2JB4000E3`)
- **Android Action Gateway** (`apps/mother-android/app/src/main/java/com/sakhie/mother/actions/`):
  - `AndroidActionModels.kt`, `AppLaunchAction.kt` (allowlisted safe apps: YouTube, WhatsApp, Spotify, YouTube Music, Settings, Clock, Camera), `MediaAction.kt` (`play`, `pause`, `stop`, `next`, `previous`, `volume_set`), `AndroidActionGateway.kt` (includes `travel.open_uber` with safe browser fallback, one-shot `travel_handoff_pending` flag, `FloatingBubbleService.show()` for `travel.open_uber` and `app.open`, and `app.return_to_sakhie`).
- **Restricted Opt-in AccessibilityService**: `SakhieAccessibilityService.kt` + `res/xml/accessibility_service_config.xml` (explicit opt-in only; tracks only foreground package name; performs `back`, `scroll`, and non-password `click`; zero covert monitoring, zero OTP/PIN/password capture; never clicks Uber booking/payment controls).
- **Physical Activation**: `SakhieQuickSettingsTile.kt` (`TileService` Quick Settings tile *"Talk to Sakhie"*).
- **Floating Bubble**: `FloatingBubbleService.kt` (draggable overlay over YouTube, Uber, and `app.open` apps; no covert always-listening mic).
- **Backend Allowlist & Travel State Machine**: Extended `services/api/actions_router.py` (`app.return_to_sakhie`) and `services/api/travel_router.py` (migration `0007_manual_fare_handoff`, phonetic `ISKCON` STT variants `"iskan"`, `"iskon"`, `"iscon"`, `"ಇಸ್ಕಾನ್"`, `"इस्कॉन"`, `"इस्कन"`) supporting manual Uber fare handoff (`UBER_HANDOFF_WAITING_FARE`, `user_reported` provenance, `UBER_HANDOFF_BOOKING`, `USER_REPORTED_BOOKED`, `USER_REPORTED_CANCELLED`, `booking_verified_by_provider=false`, single-use confirmations, 15-minute expiration, `GET /api/v1/travel/active`). Works without Uber API credentials; automatic fare retrieval remains optional behind `UBER_SERVER_TOKEN`.
- **Brain v`0.7.0` & Groq Router**: Extended `services/agent-brain/brain.py` and `llm_router.py` with `travel.report_fare`, `travel.report_outcome`, `app.return_to_sakhie`, immediate `pickup=my_location` handoff on `LOCATION_RESOLUTION`, same-language `spoken_reply` enforcement, and EN/KN/HI/Kanglish/Hinglish fare/outcome classification.
- **Android Return Lifecycle**: `MainActivity.onResume()` displays the Uber return banner **once** without auto-activating the microphone, and `app.return_to_sakhie` clears it cleanly.

## Automated & Physical-Device Verification Results (`2026-12-31`)
- Database migration (`services/api` on live PostgreSQL `5433`): `alembic upgrade head` → **`0007_manual_fare_handoff (head)`**.
- FastAPI (`services/api`): `python -m pytest -v` → **12 passed, 0 failed**.
- Agent Brain (`services/agent-brain`): `python -m pytest -v` → **7 passed, 0 failed**.
- Next.js (`apps/family-web`): `npm run lint` → **0 errors, 0 warnings**; `npm run build` → **passed (15/15 static routes)**.
- Android APK (`apps/mother-android`): `:app:assembleDebug` → **`BUILD SUCCESSFUL in 53s`**; installed & launched on iQOO `10BE7C2JB4000E3`.
- **Physical iQOO live evidence (PostgreSQL & Cortex logs)**:
  - `travel.open_uber` → `completed` (`Opened Uber for review`, floating Sakhie bubble visible over Uber).
  - Manual fare reported verbally → `TravelRequest` persisted `reported_fare_amount: 599`, `estimate_source: user_reported`, `handoff_count: 1`, `booking_verified_by_provider: false`.
  - Verbal cancel → transitioned to `CANCELLED`.
  - `app.return_to_sakhie` → `completed` (`Returned to Sakhie` without AccessibilityService).
  - Kannada devotional music request (`'ಮಗ ನನಗೆ ಒ ಅನುಮಾನ ಭಜಾನೆ ಹಾಕು'`) → routed to `music.play` → `playing` (`Playing in YouTube (WtfX3-bF0-A)`).

## Known Platform Notes
- On iQOO/OriginOS, background battery management may suspend/kill Sakhie when YouTube plays loudly in the foreground (audio focus takeover); tapping the floating Sakhie bubble or **"Back to App"** notification stops YouTube and returns cleanly. Setting Sakhie Battery Usage to **Unrestricted** avoids background kills.
- Optional `SakhieAccessibilityService` remains opt-in (disabled by default); `app.return_to_sakhie` works without it.

## Documentation
- [docs/gate4a-sakhie-everywhere.md](gate4a-sakhie-everywhere.md)
- [docs/actions.md](actions.md)
- [docs/memory.md](memory.md)
- [docs/api.md](api.md)
- [docs/reminders.md](reminders.md)
- [docs/consent-and-auth.md](consent-and-auth.md)
