

Sakhie is a care-first, voice-first Android companion for elderly mothers, with a
consent-authorized family dashboard and an independently controlled backend.

## Current Gate 0 scope

- Native Android app foundation
- Next.js family dashboard foundations
- FastAPI session-minting backend
- Self-hosted Voqalize Python Brain
- Initial PostgreSQL and application schemas
- Secure environment-based secret handling

## Repository layout

- `apps/mother-android/`: Kotlin + Jetpack Compose application
- `apps/family-web/`: Next.js + TypeScript family dashboard
- `services/api/`: FastAPI backend
- `services/agent-brain/`: Voqalize Python Brain
- `infrastructure/`: PostgreSQL and Redis local services
- `docs/`: architecture, security, integrations, and verification

## Run locally

Start PostgreSQL and Redis (override `POSTGRES_HOST_PORT` if `5432` is already in use):

```powershell
$env:POSTGRES_HOST_PORT = "5433"
docker compose -f infrastructure/docker-compose.yml up -d
```

Python backend and Brain:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r services/api/requirements.txt
.\.venv\Scripts\python.exe -m pip install -r services/agent-brain/requirements.txt

Copy-Item .env.example .env
# Fill Voqalize and provider values in .env only.

# Run migrations
cd services/api
$env:DATABASE_URL = "postgresql+psycopg://sakhie:sakhie@127.0.0.1:5433/sakhie"
..\..\.venv\Scripts\alembic.exe upgrade head

# Run Agent Brain
cd ../agent-brain
..\..\.venv\Scripts\python.exe run_brain.py

# In another terminal, run FastAPI
cd services/api
$env:DATABASE_URL = "postgresql+psycopg://sakhie:sakhie@127.0.0.1:5433/sakhie"
$env:REDIS_URL = "redis://127.0.0.1:6379/0"
..\..\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Run tests:

```powershell
cd services/api
..\..\.venv\Scripts\python.exe -m pytest -v

cd ../agent-brain
..\..\.venv\Scripts\python.exe -m pytest -v
```

Dashboard:

```powershell
cd apps/family-web
npm install
npm run dev
```

Android:

```powershell
.\\.gradle-runtime\\gradle-8.11.1\\bin\\gradle.bat `
  -p apps/mother-android :app:assembleDebug
```

## Verification status

See [docs/status.md](docs/status.md), [docs/api.md](docs/api.md), [docs/reminders.md](docs/reminders.md), and [docs/consent-and-auth.md](docs/consent-and-auth.md).
