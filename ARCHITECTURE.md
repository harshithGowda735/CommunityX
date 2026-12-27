# Sakhie architecture

```text
Android -> FastAPI /api/v1/voice/start -> Voqalize sessions.connect
        -> Voqalize WebRTC -> Cortex -> Python Sakhie Brain
                                    -> FastAPI and PostgreSQL services

Family dashboard -> FastAPI -> PostgreSQL
```

## Security boundary

The Android app and family dashboard never receive or store Voqalize secret keys.
The FastAPI service holds `VOQALIZE_SECRET_KEY` server-side and relays short-lived
session connect parameters unchanged to authenticated clients.
