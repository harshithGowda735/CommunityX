# Sakhie Gate 2 API Reference

All Gate 2 endpoints are mounted under `/api/v1` in `services/api/gate2_router.py`.
Gate 0 endpoints (`/health`, `/api/v1/health`, `/api/v1/voice/start`) remain unchanged.

## Authentication
| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/api/v1/auth/register` | Register a `son` or `mother` account (`scrypt` password hash) |
| `POST` | `/api/v1/auth/login` | Authenticate and issue an opaque bearer token (`auth_sessions`) |
| `POST` | `/api/v1/auth/logout` | Revoke the current session token |
| `GET` | `/api/v1/auth/me` | Return current authenticated user |

## Family Pairing
| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/api/v1/families` | Auth user | List family relationships |
| `POST` | `/api/v1/families/request` | `son` only | Request pairing with mother email |
| `POST` | `/api/v1/families/{id}/accept` | `mother` only | Accept pairing request |
| `POST` | `/api/v1/families/{id}/revoke` | `mother` only | Revoke pairing access |

## Consent & Privacy
| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/api/v1/mothers/{mother_id}/consent` | Mother or accepted son | Read privacy permissions & `can_edit` |
| `PUT` | `/api/v1/mothers/{mother_id}/consent` | `mother` only | Update consent permissions (audit-logged) |

## Reminders (Son-Controlled)
| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/api/v1/reminders?mother_id=...` | Mother or accepted son | List reminders with history (consent-gated for son) |
| `GET` | `/api/v1/reminders/due?mother_id=...` | Mother or accepted son | List due reminders for voice delivery |
| `POST` | `/api/v1/reminders` | **Accepted `son` only** | Create reminder |
| `GET` | `/api/v1/reminders/{id}` | Mother or accepted son | Fetch reminder and full event history |
| `PATCH` | `/api/v1/reminders/{id}` | **Accepted `son` only** | Edit reminder |
| `POST` | `/api/v1/reminders/{id}/pause` | **Accepted `son` only** | Pause reminder |
| `POST` | `/api/v1/reminders/{id}/resume` | **Accepted `son` only** | Resume reminder |
| `POST` | `/api/v1/reminders/{id}/cancel` | **Accepted `son` only** | Cancel reminder |
| `POST` | `/api/v1/reminders/{id}/events` | Mother or accepted son | Record structured voice lifecycle event (idempotent) |

## Dashboard, Activity, Conversations, Safety & Live Updates
| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/api/v1/dashboard/summary?mother_id=...` | Mother or accepted son | Real backend overview summary |
| `GET` | `/api/v1/activity?mother_id=...&page=&page_size=` | Mother or accepted son | Paginated, consent-filtered activity timeline |
| `GET` | `/api/v1/conversations?mother_id=...&language=&date_from=&date_to=` | Mother or accepted son | Paginated, consent-gated conversation history |
| `POST` | `/api/v1/conversations/turns` | `mother` only | Record a voice conversation turn |
| `GET` | `/api/v1/safety/alerts?mother_id=...` | Mother or accepted son | List safety alerts (consent-gated) |
| `POST` | `/api/v1/safety/alerts` | Mother or accepted son | Create safety alert (`is_simulation` supported) |
| `POST` | `/api/v1/safety/alerts/{id}/resolve` | Accepted `son` only | Mark safety alert followed up / resolved |
| `GET` | `/api/v1/audit-events?mother_id=...` | Mother or accepted son | Recent audit log entries |
| `GET` | `/api/v1/events/stream?mother_id=...&token=...` | Mother or accepted son | SSE live updates stream (with heartbeat) |
