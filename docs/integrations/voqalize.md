# Voqalize integration

## Verified agent

- Organization: Sakhie (slug: `vId-fqut`, ID: `06b3106c-e7c7-7ffb-8000-680502a0e1ac`)
- Agent: Sakhie Companion
- Agent ID: `06b3106e-0afb-7ee4-8000-072a60f60d3d`
- Status: `active`, `stage: configured`
- Type: `self_hosted`
- Transport: `cortex`
- Brain URL: `wss://cortex.prod.voqalize.com`
- SDK: `voqalize-agent-sdk==0.18.0`
- Playground: `https://app.voqalize.com/agents/06b3106e-0afb-7ee4-8000-072a60f60d3d/playground?o=06b3106c-e7c7-7ffb-8000-680502a0e1ac`
- Live session verified: **not yet** (`brain_verified_at: null`, `first_live_session_at: null`)

## Android SDK

- Coordinate: `com.voqalize:voqalize-android:0.1.0-beta.1`
- Package: `com.voqalize.android`
- Verified `VoqalizeClient` API methods (via `javap`):
  - `connect(sessionJson: String, enableMic: Boolean, enableCamera: Boolean)`
  - `disconnect()`
  - `release()`
- Minimum SDK: 26
- Compile SDK: 36
- AGP: 8.9.1
- App behavior (`apps/mother-android/app/src/main/java/com/sakhie/mother/MainActivity.kt`):
  - Requests `android.permission.RECORD_AUDIO` at runtime before calling `/api/v1/voice/start`
  - Uses `lifecycleScope` to fetch session JSON and connect
  - Provides **End Call** button invoking `voiceClient.disconnect()`
  - Releases resources in `onDestroy()` via `voiceClient.release()`

## Session security

The Android app calls FastAPI (`POST /api/v1/voice/start`). FastAPI calls
`https://signal.voqalize.com/api/v1/sessions.connect` with `VOQALIZE_SECRET_KEY`
from `.env`, then relays the short-lived response unchanged. Live test returned
HTTP `200` with `session_id` `8230b664-88ef-489f-971b-cb83b8777a1b`. No secret is
compiled into the APK, JavaScript, or Git.

## Antigravity MCP note

Voqalize's OAuth metadata advertises `client_id_metadata_document_supported: true`,
but `/mcp/authorize` currently rejects Antigravity's CIMD URL. Connecting via
`mcp-remote` (`npx.cmd -y mcp-remote https://app.voqalize.com/mcp/`) works and
exposes all 53 Voqalize MCP tools.
