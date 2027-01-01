# Sakhie Gate 4B — Intelligent Scam Protection, Advanced Voqalize, Cross-App Safety, Reliable Reminders & Calling-Agent Foundation

Baseline commit: `f786a187aff2fbbee171b3a7905d3e2cfdf8a511` (`main`).

## Architecture & Pipelines

### Pipeline A — Scam Safety
`NotificationListenerService` (opt-in, NO `READ_SMS`/`RECEIVE_SMS`)
→ On-device privacy filter & OTP/number redaction
→ `POST /api/v1/safety/analyze`
→ Deterministic risk rules (hard floor) + optional Groq contextual enrichment
→ `SafetyAlert` incident (`0008_gate4b_safety_and_calling`) + SSE push (`safety.alert_created`)
→ Brain retrieves active incident (`GET /api/v1/safety/incidents/active`)
→ Streaming urgent warning first, then explanation & single-question multilingual follow-up
→ Mother answers saved via `POST /api/v1/safety/incidents/{id}/answer` (redacted)
→ Safety Centre (`/dashboard/safety`) updates live within `safety_alert_sharing` consent.

### Pipeline B — Reliable Reminders & Calling Foundation
Son creates reminder
→ Backend persists authoritative state
→ Android `ReminderScheduler` (`AlarmManager.setExactAndAllowWhileIdle` with `setAndAllowWhileIdle` fallback)
→ `ReminderAlarmReceiver` posts accessible notification (*"I have done it"*, *"Remind again"*, *"Couldn't do it"*) + local `TextToSpeech`
→ `ReminderActionReceiver` posts explicit response event (never auto-marks acknowledged on post/speech)
→ `ReminderBootReceiver` reconciles alarms on reboot & timezone change
→ Optional escalation policy (`reminder_escalation_policies`) & `TelephonyProvider` abstraction (`reminder_call_attempts`).

### Pipeline C — Deep Voqalize Integration (`brain.py` v`0.8.0`)
- `AckConfig(enabled=True)` for warm thinking acknowledgements.
- `IdleConfig(timeout_ms=15000)` + `on_user_idle` for a single gentle check-in when a safety/travel prompt is unanswered.
- `on_finalize`, `on_session_end`, and `on_error` lifecycle callbacks.
- Multi-chunk streaming `SpeechChunk` output for urgent scam warnings.
- Same-language `spoken_reply` preservation (EN/KN/HI/Kanglish/Hinglish).

### Pipeline D — Safe Cross-App Navigation
- PhonePe (`com.phonepe.app`) and Google Pay (`com.google.android.apps.nbu.paisa.user`) allowlisted for **`app.open` ONLY**.
- Hard financial-package denylist in **both** backend (`services/api/actions_router.py` → `403`) and Android (`SakhieAccessibilityService.kt` → refuses `scroll`/`click`).
- Zero automation of payments, transfers, UPI PIN entry, OTP entry, or authentication.

## Capability Status

| Capability | Status | Notes |
|---|---|---|
| Deterministic scam engine & OTP redaction | Implemented & automated-tested | Hard floor independent of LLM; never claims APK binary was scanned |
| Safety incident follow-up engine & SSE | Implemented & automated-tested | Reuses `SafetyAlert` (`0008_gate4b_safety_and_calling`) |
| Voqalize `AckConfig`, `IdleConfig`, lifecycle hooks, streaming warnings | Implemented & automated-tested | Verified against installed `voqalize.sdk` signatures |
| Opt-in `NotificationListenerService` | Implemented & APK-build verified | Requires user to enable *Sakhie Safety Listener* in Android Settings; NO `READ_SMS`/`RECEIVE_SMS`; includes 5-minute duplicate-notification dedupe (`isDuplicate`) |
| PhonePe / Google Pay safe launch & accessibility block | Implemented & automated-tested | Launching only; zero financial automation; explicit `unsupported` messages in `AndroidActionGateway` and `403` in `actions_router.py` |
| `AlarmManager` reliable reminders + reboot/timezone receiver | Implemented & APK-build verified | Delivery separated from acknowledgement; subject to Android permissions / force-stop / OEM battery optimization |
| Calling-agent foundation (`TelephonyProvider` + `SimulatedTelephonyProvider`) | Implemented & automated-tested (simulation only) | Real PSTN calls disabled (`SAKHIE_TELEPHONY_PROVIDER=disabled`) until approved Indian provider credentials, DLT/consent compliance & explicit mother opt-in are configured |

## Audit Verification Summary (`2027-01-01`)
- **Database**: `alembic current` → `0008_gate4b_safety_and_calling (head)` on live PostgreSQL `127.0.0.1:5433`.
- **FastAPI (`services/api`)**: **16 passed, 0 failed** (`pytest -v`, live PostgreSQL + Redis).
- **Agent Brain (`services/agent-brain`)**: **10 passed, 0 failed** (`pytest -v`, includes 6-turn continuous session test + inbound `/brain` auth & health checks).
- **Family Dashboard (`apps/family-web`)**: `npm run lint` → 0 errors; `npm run build` → 15/15 static routes.
- **Physical Android Gate 4B test**: **Pending USB reconnect** (`10BE7C2JB4000E3` not attached).

## Notification Access & Reminder Permissions Setup
- **Notification Access**: Android Settings → Apps → Special app access → Notification access → enable **Sakhie Safety Listener**.
- **Exact Alarms**: Android Settings → Apps → Sakhie → Alarms & reminders → Allow. Without it, `ReminderScheduler` gracefully falls back to `setAndAllowWhileIdle`.
- **Battery (iQOO/OriginOS)**: Set Sakhie Battery Usage to **Unrestricted** to reduce background process suspension.

## Environment Variables (Calling Foundation)
```env
# Keep disabled until an approved Indian PSTN provider + compliance approval exist
SAKHIE_TELEPHONY_PROVIDER=disabled   # disabled | simulated
```
