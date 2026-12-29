# Sakhie Release Status (Gate 0, Gate 2 & Gate 3)

## Gate 0 — Complete (Verified)
- PostgreSQL 16 (`127.0.0.1:5433`), Redis 7.4.12 (`127.0.0.1:6379`), FastAPI (`127.0.0.1:8001`), Voqalize Cortex Brain (`aurivox-1/rohan`, `en-IN`, `patience: 7`).
- Live physical-device verification on iQOO `10BE7C2JB4000E3` (`I2302`).

## Gate 2 — Complete (Automated + Live API + Physical iQOO Verified)
- Migrations `0002_gate2` and `0003_qr_pairing` applied.
- Passwordless QR pairing, Son/Daughter roles, personalized child caller name, son-controlled reminders, consent-gated conversations, safety centre, SSE live updates, and physical iQOO reminder delivery & verbal acknowledgement verified (`have ur food`, `status=acknowledged`).

## Gate 3 — Complete (Automated + Built + Installed on iQOO)
- **Database migration**: `0004_gate3_memory (head)` applied on PostgreSQL `5433` (**17 tables** total including `memories` and `memory_events`).
- **Backend Memory APIs** (`services/api/memory_router.py`): Full CRUD, candidate extraction with duplicate & contradiction detection, confirmation superseding contradicted records, versioned corrections, archival, explicit-confirmation deletion, minimal contextual retrieval (`confirmed` only), consent key `memory_sharing` (default `false`), and audit trail.
- **Agent Brain** (`services/agent-brain/brain.py` v`0.3.0`): Conservative candidate extraction (blocks sensitive OTP/PIN/bank terms), asks explicit confirmation before saving, handles contradiction wording, and grounds recall strictly in confirmed backend memories. Preserves `aurivox-1/rohan` and caller-name greeting.
- **Mother Android Redesign** (`apps/mother-android`): Warm ivory (`#FBF8F1`), botanical green (`#315746`), and honey gold (`#E9BB73`) Material 3 design system (`SakhieTheme.kt`), 3 elderly-friendly tabs (**Home** with 148dp pulsing voice button, **Reminders** display-only, **Memories** with *"That's right" / "Change this" / "Forget"* + sharing toggle), ≥48dp touch targets, QR pairing preserved. Installed on iQOO `10BE7C2JB4000E3`.
- **Son/Daughter Dashboard** (`apps/family-web`): Added read-only `/dashboard/memories` insights page with category/status filters, consent-gated empty state, sidebar navigation entry, overview sharing link, and `memory_sharing` consent toggle label.

## Automated Tests & Builds
- FastAPI (`services/api`): `python -m pytest -v` → **7 passed, 0 failed** (`test_app.py`, `test_gate2.py`, `test_gate3_memory.py`).
- Agent Brain (`services/agent-brain`): `python -m pytest -v` → **3 passed, 0 failed** (`test_brain.py`).
- Next.js (`apps/family-web`): `npm run lint` → **0 errors, 0 warnings**; `npm run build` → **passed** (15/15 static routes).
- Android APK (`apps/mother-android`): `:app:assembleDebug` → **`BUILD SUCCESSFUL`** (37 tasks).

## Documentation
- [docs/api.md](api.md)
- [docs/memory.md](memory.md)
- [docs/reminders.md](reminders.md)
- [docs/consent-and-auth.md](consent-and-auth.md)
- [docs/integrations/voqalize.md](integrations/voqalize.md)
