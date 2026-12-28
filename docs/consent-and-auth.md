# Consent, Pairing & Authorization

## Authentication
- Passwords hashed with `hashlib.scrypt` and per-user random salts.
- Opaque bearer tokens generated with `secrets.token_urlsafe(32)`; only SHA-256 digests are stored in `auth_sessions`.
- Tokens have expiration timestamps and can be revoked via `/api/v1/auth/logout`.
- No hardcoded secrets or insecure demo logins exist.

## Relationship-Based Authorization
- A son can only access a mother's data when a `family_relationships` row exists with `status = "accepted"`.
- Pending or revoked relationships return HTTP `403`.
- Only the mother can accept or revoke a pairing request.
- Changing IDs in request URLs or bodies is always validated server-side.

## Mother-Owned Privacy & Consent
Permissions stored in `consent_preferences`:
- `conversation_transcript_sharing` (default: `false`)
- `activity_sharing` (default: `true`)
- `reminder_status_sharing` (default: `true`)
- `safety_alert_sharing` (default: `true`)
- `voice_note_sharing` (default: `false`)

Only the mother may update her consent preferences (`PUT /api/v1/mothers/{mother_id}/consent`). Sons receive a read-only view and HTTP `403` on write attempts. When `conversation_transcript_sharing` is disabled, `/api/v1/conversations` redacts `text` to `null` and sets `transcript_restricted: true`.

## Audit Trail
Privileged actions write immutable entries to `audit_events`: registration, login/logout, pairing request/accept/revoke, reminder lifecycle changes, consent updates, and safety alert creation/resolution.
