# Voqalize integration

## Verified agent

- Organization: Sakhie (slug: `vId-fqut`, ID: `06b3106c-e7c7-7ffb-8000-680502a0e1ac`)
- Agent: Sakhie Companion
- Agent ID: `06b3106e-0afb-7ee4-8000-072a60f60d3d`
- Status: `active`, `stage: embedded`
- Type: `self_hosted`
- Transport: `cortex`
- Brain URL: `wss://cortex.prod.voqalize.com`
- SDK: `voqalize-agent-sdk==0.18.0`
- Playground: `https://app.voqalize.com/agents/06b3106e-0afb-7ee4-8000-072a60f60d3d/playground?o=06b3106c-e7c7-7ffb-8000-680502a0e1ac`
- Live verification:
  - `first_live_session_at`: `2026-12-28T12:24:45.736040+00:00`
  - `brain_verified_at`: `2026-12-28T12:31:34.042945+00:00`
  - `last_session_at`: `2026-12-28T12:31:34.042945+00:00`
  - `getting_started.done`: `true`

## Voice & language configuration

Audio voice is configured **per session on both legs (`tts` and `stt`)**:
- **Warm Indian male voice**: `aurivox-1/rohan` (`en-IN`)
- **Turn-taking patience**: `7` (gentler pauses for elderly speakers)
- **FastAPI `sessions.connect`** (`services/api/main.py`):
  ```json
  {
    "config": {
      "tts": { "voice": "aurivox-1/rohan", "language": "en-IN" },
      "stt": { "languageTag": "en-IN", "patience": 7 }
    }
  }
  ```
  *(Note: `sessions.connect` protobuf uses `stt.languageTag`, not `stt.languages`.)*
- **Agent Brain `on_session_start`** (`services/agent-brain/brain.py`):
  Calls `await session.configure(Config(stt=SttConfig(languages=["en-IN"], patience=7), tts=TtsConfig(language="en-IN", voice="aurivox-1/rohan")))`.

## Android SDK

- Coordinate: `com.voqalize:voqalize-android:0.1.0-beta.1`
- Package: `com.voqalize.android`
- Verified `VoqalizeClient` API methods (via `javap`):
  - `connect(sessionJson: String, enableMic: Boolean, enableCamera: Boolean)` (must be called on `Dispatchers.Main`)
  - `disconnect()` (called on `Dispatchers.Main`)
  - `release()`
- Minimum SDK: 26, Compile SDK: 36, AGP: 8.9.1
- App behavior (`apps/mother-android/app/src/main/java/com/sakhie/mother/MainActivity.kt`):
  - Requests `android.permission.RECORD_AUDIO` at runtime before calling `/api/v1/voice/start`
  - Fetches session JSON on `Dispatchers.IO`, calls `connect(...)` on `Dispatchers.Main`
  - Provides **End Call** button invoking `voiceClient.disconnect()` on `Dispatchers.Main`
  - Releases resources in `onDestroy()` via `voiceClient.release()`

## Session security

The Android app calls FastAPI (`POST /api/v1/voice/start`). FastAPI calls
`https://signal.voqalize.com/api/v1/sessions.connect` with `VOQALIZE_SECRET_KEY`
from `.env`, then relays the short-lived response unchanged. No secret is
compiled into the APK, JavaScript, or Git.

## Antigravity MCP note

Voqalize's OAuth metadata advertises `client_id_metadata_document_supported: true`,
but `/mcp/authorize` currently rejects Antigravity's CIMD URL. Connecting via
`mcp-remote` (`npx.cmd -y mcp-remote https://app.voqalize.com/mcp/`) works and
exposes all 53 Voqalize MCP tools.
