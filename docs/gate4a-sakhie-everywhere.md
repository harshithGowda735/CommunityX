# Gate 4A — Sakhie Everywhere

System-wide Android accessibility and cross-app action execution built on top of the existing Voqalize + Groq (`openai/gpt-oss-20b`, `audira-multi`) architecture.

## Architecture

```text
Floating Sakhie Bubble / Quick Settings Tile
                  |
                  v
        Sakhie Android App
                  |
                  v
          Voqalize Runtime
                  |
                  v
    Self-Hosted Brain (v0.6.0)
                  |
                  v
  Groq Multilingual Tool Router
                  |
                  v
     FastAPI Action Allowlist
                  |
                  v
      Android Action Gateway
        /        |        \
   Intents   Media API   Accessibility
```

## Components Added / Extended
- **Android Action Gateway** (`apps/mother-android/app/src/main/java/com/sakhie/mother/actions/`):
  - `AndroidActionModels.kt`: `AndroidAction`, `ActionResult`, `ActionPermission`
  - `AppLaunchAction.kt`: Allowlisted app launching (`YouTube`, `WhatsApp`, `Spotify`, `YouTube Music`, `Settings`, `Clock`, `Camera`)
  - `MediaAction.kt`: System-wide `AudioManager` controls (`play`, `pause`, `stop`, `next`, `previous`, `volume_set`)
  - `AndroidActionGateway.kt`: Centralized validator, permission checker, executor, and honest result reporter
- **Restricted Opt-in AccessibilityService**:
  - `SakhieAccessibilityService.kt` + `res/xml/accessibility_service_config.xml`
  - Explicitly opt-in via Android Accessibility Settings; tracks only foreground package name and performs requested `back`, `scroll`, and non-password `click`.
  - **Privacy guarantees**: no covert screen monitoring, no keylogging, no screenshots, no OTP/PIN/password access, no arbitrary screen contents sent to Groq.
- **Physical Activation**:
  - `SakhieQuickSettingsTile.kt` (`TileService`) — official Android Quick Settings tile (*"Talk to Sakhie"*).
- **Floating Bubble**:
  - `FloatingBubbleService.kt` — draggable overlay over YouTube and other apps (requires explicit `SYSTEM_ALERT_WINDOW`). Never records audio continuously.
- **Backend Allowlist** (`services/api/actions_router.py`):
  - Validates `app.open` targets, volume bounds (`0..100`), scroll directions (`up`/`down`), `accessibility.click` target description, and confirmation policies (`family.call_request` requires explicit confirmation).
- **Brain v`0.6.0` & Groq Router** (`services/agent-brain/brain.py`, `llm_router.py`):
  - Accepts minimal `foreground_app` and `activation_source` context on session start.
  - Preserves all Gate 0/2/3/4 reminder, memory, and music tools.

## Temple Travel Assistance (Uber Auto)
- **State machine** (`services/api/travel_router.py`, migration `0006_temple_travel`):
  `IDLE` → `DESTINATION_REQUIRED` → `LOCATION_RESOLUTION` → `AWAITING_CONFIRMATION` → `BOOKING` → `BOOKED` / `FAILED` / `CANCELLED`
- **Capabilities reported separately (honest reporting)**:
  - **Official Uber Price Estimates API**: Implemented; activates automatically when `UBER_SERVER_TOKEN` is set in backend `.env`. **Currently not configured locally**, so no fare is ever fabricated.
  - **Official Uber Ride Request Deep Link (`https://m.uber.com/ul/?...`)**: Implemented & verified in `AndroidActionGateway` (`travel.open_uber`) with verified pickup & temple dropoff prefilled.
  - **Autonomous Uber Booking**: **Not permitted without official Uber partner booking API credentials** and explicit mother confirmation (`explicit_confirmation: true`, non-expired estimate).
- **Privacy**: On-demand location permission only (`ACCESS_FINE_LOCATION` / `ACCESS_COARSE_LOCATION`). No continuous tracking, no screen scraping of Uber.

## Limitations & Security Boundaries
- Payments, bookings, security setting changes, and shell commands are **not permitted**.
- Universal support across all third-party apps is **not claimed**; unsupported apps return an honest `unsupported` / `failed` / `permission_required` result.
- Physical cross-app verification requires USB-connecting the iQOO (`10BE7C2JB4000E3`) and explicitly enabling Accessibility in Android Settings.
