# Reminder Lifecycle & Son-Controlled Care

## Strict Ownership Rule
- **Only an authenticated, paired son** may create, edit, schedule, pause, resume, or cancel reminders.
- Backend endpoints enforce `require_son_for_mother(...)` and return HTTP `403` to mothers or unrelated accounts.
- The Android app (`apps/mother-android`) contains **zero** reminder-management controls.

## Statuses
- `scheduled` — Created by son and waiting for scheduled delivery time.
- `delivered` — Spoken/delivered by Sakhie. **Delivery never marks a reminder acknowledged.**
- `acknowledged` — Explicitly confirmed verbally by the mother (`reminder.acknowledged`).
- `not_completed` — Mother explicitly stated she has not completed it yet (`reminder.not_completed`).
- `missed` — Mother reported she cannot complete it (`reminder.unable_to_complete`).
- `paused` — Temporarily paused by son.
- `cancelled` — Permanently cancelled by son.

## Structured Voice Events
- `reminder.delivered`
- `reminder.acknowledged`
- `reminder.not_completed`
- `reminder.repeat_requested`
- `reminder.unable_to_complete`

Events accept an optional `idempotency_key` so retries never duplicate delivery counts or acknowledgements. When `voice_session_id` is supplied, the backend verifies that the session belongs to the same mother account.

## Timezone Handling
Every reminder stores an IANA timezone (defaulting to the mother's configured timezone, e.g. `Asia/Kolkata`) validated with Python `zoneinfo.ZoneInfo`.
