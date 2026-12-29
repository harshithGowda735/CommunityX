# Gate 4 Safe Action Execution & Music Playback

Family messaging and voice notes are **explicitly out of scope** and excluded from Gate 4.

## Schema (`0005_gate4_actions`)
- **`action_executions`**: `id`, `mother_id`, `requested_by_id`, `voice_session_id`, `action_type`, `arguments_json`, `authorization_result`, `confirmation_required`, `confirmed_at`, `status`, `result_detail`, `idempotency_key`, `audit_event_id`, `created_at`, `updated_at`.

## Allowed Action Types
- `music.play` (requires non-empty `query`; authorized immediately for mother device)
- `music.pause`, `music.resume`, `music.stop`
- `assistant.help`
- `family.call_request` (**consequential** — requires explicit confirmation via `POST /api/v1/actions/{id}/confirm`)

## API Endpoints (`/api/v1/actions`)
- `POST /api/v1/actions/propose` — validates auth, relationship, arguments, confirmation policy, and idempotency key; writes audit event.
- `POST /api/v1/actions/{id}/confirm` — mother-only (`403` for son/daughter).
- `POST /api/v1/actions/{id}/status` — mother-device-only; reports real states (`loading`, `playing`, `paused`, `stopped`, `completed`, `failed`).
- `GET /api/v1/actions/pending?mother_id=...` — mother-device-only polling for executable actions.
- `GET /api/v1/actions?mother_id=...` — consent-gated action history for the family dashboard.

## Honest Playback Guarantee
The Brain proposes actions and never claims playback succeeded before Android executes the media intent (`MediaStore.INTENT_ACTION_MEDIA_PLAY_FROM_SEARCH`) and confirms status back to FastAPI.
