# Gate 3 Long-Term Memory Architecture

## Privacy & Ownership Rules
- **Mother owns every memory.** Only the mother may create candidates, confirm, edit, archive, or forget memories (`403` for son/daughter and unrelated families).
- Master consent key `memory_sharing` defaults to **`false`**. Sons/daughters only see memories where **both** `memory_sharing == true` and `memory.shared_with_family == true`.
- Internal confidence scores are never exposed to the mother or son/daughter UI.
- Forgetting a memory requires explicit `confirmed: true` (`400` otherwise).
- Sensitive terms (`otp`, `password`, `pin`, `cvv`, `bank account`, `upi`, `aadhaar`, `pan card`) are blocked from extraction.

## Schema (`0004_gate3_memory`)
- **`memories`**: `id`, `mother_id`, `category`, `content`, `normalized_key`, `status` (`pending` | `confirmed` | `superseded` | `archived` | `deleted`), `confidence`, `shared_with_family`, `source_session_id`, `source_note`, `supersedes_id`, `version`, `last_confirmed_at`, `deleted_at`, `created_at`, `updated_at`.
- **`memory_events`**: immutable audit/history table (`memory.candidate_created`, `memory.contradiction_detected`, `memory.confirmed`, `memory.superseded`, `memory.corrected`, `memory.archived`, `memory.forgotten`).

## API Endpoints (`/api/v1/memories`)
- `GET /api/v1/memories?mother_id=...`
- `GET /api/v1/memories/pending?mother_id=...`
- `GET /api/v1/memories/insights?mother_id=...`
- `GET /api/v1/memories/retrieve?mother_id=...&query=...` (confirmed memories only)
- `GET /api/v1/memories/{id}`
- `POST /api/v1/memories/candidates` (duplicate + contradiction detection; always starts `pending`)
- `POST /api/v1/memories/{id}/confirm` (mother-only; supersedes contradicting memory if confirmed)
- `PATCH /api/v1/memories/{id}` (mother-only; increments `version`)
- `POST /api/v1/memories/{id}/archive` (mother-only)
- `POST /api/v1/memories/{id}/forget` (mother-only; requires `confirmed: true`)
