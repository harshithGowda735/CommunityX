# Sakhie

**A voice-first AI companion for elderly parents — and a little more peace of mind for the families who love them.**

[![Platform](https://img.shields.io/badge/Android-Kotlin%20%2B%20Compose-315746)](#the-engineering-behind-sakhie)
[![Voice Runtime](https://img.shields.io/badge/Voice-Voqalize%200.18.0-a56f32)](#the-voice-engine-behind-the-relationship-voqalize)
[![Backend](https://img.shields.io/badge/Backend-FastAPI%20%2B%20PostgreSQL%20%2B%20Redis-315746)](#the-engineering-behind-sakhie)
[![Dashboard](https://img.shields.io/badge/Dashboard-Next.js%2016%20%2B%20TypeScript-556159)](#the-engineering-behind-sakhie)

---

## The call she was waiting for

*A story about why we built Sakhie.*

Maa is seventy-five. Her son gave her a smartphone so they would never feel far apart.

It has so many buttons.

Every evening she sits by the window with it in her lap. She wants to hear a bhajan. She wants to know if this is the tablet for sugar. She wants to tell him the tulsi has new leaves.

She doesn't call. "He must be busy."

He doesn't know she is waiting. When he does call, he asks, "Khana khaya?" She says yes. Two minutes, and it is over.

She once taught him every word he knows. Now she cannot find the one button that would let him hear hers.

**Sakhie is for the hours between those two minutes.**

She only has to speak, in her own language. Her son sets her reminders and stays close to her day. He sees how her day went, so his next call starts with "Maa, tell me about the tulsi."

It is here to make sure there is something to say when he does.

> *She taught me how to speak. The least I can do is make sure she is never left in silence.*

---

## The world Maa has to navigate

Modern smartphones were not designed around the eyes, hands, languages, or daily rhythm of older adults.

- **Small buttons and unfamiliar menus** hide simple tasks like playing a bhajan, checking a reminder, or opening an app.
- **Language and digital-literacy barriers** turn everyday interactions into guesswork — especially across multilingual Indian households switching naturally between Kannada, Hindi, English, Kanglish, and Hinglish.
- **Suspicious notifications and scams** — fake bank KYC threats, shortened phishing links, unknown `.apk` attachments, and OTP requests — add real anxiety to receiving a message.
- **Distance leaves families guessing.** Adult children living in another city or country want to know whether their parent's day feels calm and safe, without turning home into a surveillance system.

According to **HelpAge India's 2024 survey** of **5,169 older people across 20 Tier I and Tier II cities in 10 states** ([HelpAge India, WEAAD 2024 press release](https://www.helpageindia.org/news/weaad-2024-press-release/)):

- **41%** had access to any digital device.
- **39%** had access to a smartphone.
- Only **1 in 5** respondents felt comfortable using digital devices.

*(These findings describe the surveyed urban sample of 5,169 older adults in 20 cities across 10 states — they are not presented as universal figures for every older person in India.)*

---

## Meet Sakhie

**Sakhie is a voice-first AI companion for elderly parents, designed to make everyday phone interactions simpler while helping families stay meaningfully connected.**

### Maa's experience — Native Android app

- **Voice-first, single-screen interface** styled in warm ivory, botanical green, and honey gold with large readable typography and a single central talk button.
- **Multilingual speech** supporting English, Kannada, Hindi, and natural code-switching (Kanglish/Hinglish) through Voqalize's `audira-multi` speech configuration and Groq routing.
- **Passwordless QR pairing** — Maa scans a QR code from her son's or daughter's dashboard; no email or password entry required on her phone.
- **Reminders without management clutter** — Maa hears reminders, acknowledges them verbally or via notification buttons, asks to repeat them, or says she could not complete them. She never has to manage reminder schedules.
- **Everyday assistance & music** — plays devotional music and bhajans directly on YouTube (`vnd.youtube:<id>`), opens allowlisted apps (YouTube, WhatsApp, Spotify, YouTube Music, Camera, Settings, Clock, PhonePe, Google Pay), and adjusts media volume.
- **Temple travel assistance** — opens Uber with verified pickup/dropoff coordinates and supports manual fare reporting when official Uber Price Estimates API credentials are not configured.
- **Scam protection warnings** — opt-in notification monitoring with on-device OTP/number redaction, calm risk warnings, and voice-guided follow-up questions.
- **Explicit confirmation before consequential actions** — Sakhie asks before preparing family call requests, opening Uber to continue after a reported fare, or saving long-term memories.

### Son's or daughter's experience — Family dashboard

- **Role-aware family accounts** (Son / Daughter) with personalized caller identity spoken on Maa's voice calls.
- **Passwordless QR pairing** to connect Maa's phone safely.
- **Son/daughter-controlled reminders** — create, edit, pause, resume, cancel, view completion ring & bar graphs, and inspect delivery vs. acknowledgement history.
- **Consent-gated activity & conversation history** — respects Maa's privacy toggles on every backend API.
- **Read-only memory insights (`/dashboard/memories`)** — view mother-approved shared memories without silently editing or deleting them.
- **Safety centre (`/dashboard/safety`)** — live SSE-updated incidents with severity, risk category, provenance, redacted evidence, indicators, advice delivered, and follow-up answers.
- **Optional reminder escalation policy** — configure delay window, quiet hours, and retry limits; mother retains explicit calling consent and opt-out control.

> **A little more independence for Maa. A little more peace of mind for the family.**
>
> Sakhie supports the relationship. It does not replace the son, daughter, or human care.

---

## A day with Maa

*(Walkthrough of implemented Sakhie flows — illustrative scenarios, not recorded production logs.)*

- **Morning — A gentle reminder**
  At her scheduled time, Maa's phone posts a reminder notification via Android `AlarmManager` with three clear choices (*"I have done it"*, *"Remind again"*, *"Couldn't do it"*) and optional local speech. When she says she completed it, the dashboard records a separate acknowledgement event.
- **Afternoon — A bhajan by voice**
  She taps the talk button and asks in Kannada for a Hanuman bhajan. Sakhie resolves a playable YouTube video on the server and launches it directly while keeping a floating Sakhie bubble available on the right edge.
- **A confusing notification — Calm protection**
  A suspicious message arrives mentioning an expired KYC and a `.apk` attachment. Sakhie's opt-in `NotificationListenerService` redacts numeric codes on-device, sends only the redacted snippet for analysis, alerts Maa *not* to download or open it, and asks short follow-up questions — never deleting messages, opening links, or pretending the APK binary itself was scanned.
- **A question about medicine — Safe boundaries**
  When Maa asks about a tablet, Sakhie stays strictly within safe companion boundaries: it reminds her of what her family scheduled, and never prescribes, diagnoses, or alters dosage instructions.
- **Going to the temple — Honest ride handoff**
  Maa says she wants to visit ISKCON Temple. Sakhie resolves the temple, opens Uber with her pickup and destination prefilled, asks her to read back the fare she sees, repeats the reported fare with `user_reported` provenance, cancels cleanly if she says no, or reopens Uber if she confirms yes. It never fabricates a fare or claims a booking Uber did not confirm.
- **Evening — A better two-minute call**
  Her son glances at the dashboard to see what Maa chose to share — reminders acknowledged, a safety incident resolved, a confirmed preference — so his call starts with warmth instead of guesswork.

---

## Voice engine, powered by Voqalize

### She just speaks. Everything else disappears.

One tap, one warm voice, in Kannada, Hindi, or English — **Voqalize** carries every syllable in real time over WebRTC while **Sakhie's own Brain** thinks, protects, remembers, and moves across her phone with her explicit consent.

### From her voice to the spoken reply

```mermaid
flowchart LR
    M["1. Maa speaks\n(EN · KN · HI)"] --> A["2. Android SDK\nVoqalize 0.1.0-beta.1"]
    A --> W["3. WebRTC Session\nVoqalize Media & Signaling"]
    W --> S["4. Speech to Text\naudira-multi · Voqalize"]
    S --> B["5. Sakhie Brain + Groq\nPython · SDK 0.18.0"]
    B --> G["6. Safety & Consent\nRules · Confirm · Redact"]
    G --> T["7. Action / API\nFastAPI · Android Gateway"]
    T --> V["8. Text to Speech\naurivox-1/rohan · Voqalize"]
    V --> R["9. Maa hears reply\nStreamed Audio"]

    classDef voqalize fill:#EAF2E4,stroke:#2F6B22,stroke-width:2px,color:#19231B;
    classDef sakhie fill:#FDF8EC,stroke:#D9A441,stroke-width:2px,color:#19231B;
    classDef user fill:#FFFFFF,stroke:#19231B,stroke-width:2px,color:#19231B;

    class M,R user;
    class A,W,S,V voqalize;
    class B,G,T sakhie;
```

> **Colour key:** <span style="color:#2F6B22">**Green nodes**</span> are powered by **Voqalize** (SDK, WebRTC, STT, TTS). <span style="color:#B88324">**Honey nodes**</span> are **Sakhie's own Brain, guardrails, backend, and Android Action Gateway**.

### Stage-by-stage ownership

| Stage | What happens | Who handles it | File in our repo |
|---|---|---|---|
| **1. Maa speaks** | Audio capture starts **only** on an explicit tap (main Talk button or Quick Settings tile) — never always-listening | Sakhie (Android) | `apps/mother-android/app/src/main/java/com/sakhie/mother/MainActivity.kt` |
| **2. Android SDK** | `VoqalizeClient` captures mic audio, manages mute/connect/disconnect, and attaches `preferred_language` | **Voqalize** | `apps/mother-android/app/src/main/java/com/sakhie/mother/MainActivity.kt` |
| **3. WebRTC session** | Carries live two-way audio with barge-in interruption and low-jitter cellular UDP | **Voqalize** | `services/api/main.py` (`POST /api/v1/voice/start`) |
| **4. Speech to text** | `audira-multi` transcribes English, Kannada, Hindi, and mixed speech (`patience=7`) | **Voqalize** | `services/agent-brain/brain.py` (`SttConfig`) |
| **5. Brain + LLM** | Self-hosted `SakhieBrain` (`voqalize-agent-sdk 0.18.0`) loads reminders, memory, travel, and safety state; Groq `openai/gpt-oss-20b` routes intent | **Sakhie** | `services/agent-brain/brain.py`, `services/agent-brain/llm_router.py` |
| **6. Safety & "yes"** | Deterministic dosage, scam, and OTP-redaction rules run **before** the LLM; consequential actions wait for explicit confirmation | **Sakhie** | `services/agent-brain/brain.py`, `services/api/safety_engine.py`, `services/api/security.py` |
| **7. Action / API** | FastAPI validates auth & consent, logs `activity_events` + SSE updates; Android Action Gateway runs allowlisted phone actions | **Sakhie** | `services/api/actions_router.py`, `services/api/travel_router.py`, `apps/mother-android/.../actions/AndroidActionGateway.kt` |
| **8. Text to speech** | `aurivox-1/rohan` streams spoken audio in Maa's chosen language inside `SpeechStart` → `SpeechChunk` → guaranteed `SpeechEnd` (`try/finally`) | **Voqalize** | `services/agent-brain/brain.py` (`TtsConfig`) |
| **9. Maa hears reply** | Calm, natural answer plays back immediately; turns persist to `conversation_turns` and stream live to the family dashboard | Sakhie + **Voqalize** | `services/api/gate2_router.py`, `apps/family-web/src/app/dashboard/chats/page.tsx` |

### What we engineered

- **Structured multilingual tool routing (`llm_router.py` + `intents.py`)**: turns natural English, Kannada, Hindi, Kanglish, and Hinglish into validated actions (`music.play`, `music.stop`, `app.open`, `app.return_to_sakhie`, `travel.*`, `safety.*`, `memory.*`, `reminder.*`, `medication.*`) — never letting an LLM run arbitrary device commands.
- **Deterministic safety checks first**:
  - *Medication safety*: dosage queries and medication mistakes bypass Groq completely so the LLM can never invent tablet counts; missing, unconfirmed, conflicting, or ambiguous prescriptions refuse safely and point Maa to her doctor or pharmacist.
  - *Scam protection*: opt-in `NotificationListenerService` redacts OTP/account numbers on device before sending anything to the backend; follow-up voice questions track answers against a structured incident.
  - *Hard financial boundary*: PhonePe and Google Pay can be opened, never automated — backend `403` blocks + Android denylist forbid automated payments, PINs, or OTP entry.
- **Production Brain lifecycle (`server.py` + `brain.py`)**: authenticated inbound `/brain` WebSocket (`allow_unverified=False` in production), duplicate-session `1013` protection, `AckConfig(enabled=True)`, `IdleConfig(timeout_ms=45000)`, Redis-backed `SessionStateStore`, structured non-secret JSON logs, and `/health/live`, `/health/ready`, `/health/providers`.
- **Android action & reminder reliability**: allowlisted `AndroidActionGateway`, direct YouTube playback + stop, floating side bubble (`FloatingBubbleService`), `SakhieQuickSettingsTile`, `ReminderScheduler` (fires overdue undelivered reminders promptly), and `ReminderAlarmReceiver` (`goAsync()` + strong `TextToSpeech` reference localized to `kn-IN` / `hi-IN` / `en-IN`).
- **Passwordless QR pairing & per-session token forwarding**: scanning the family dashboard QR gives Maa's phone a scoped `mother_token` and `api_base_url`. Every `POST /api/v1/voice/start` forwards `Authorization: Bearer <token>` into `init.sakhie_token` so the cloud Brain authenticates automatically per session with zero manual env-var copying.

### One turn, step by step

**Real example from the app:** Maa taps **Talk** (with **Kannada** selected) and says: *"I want to go to ISKCON temple."*

1. **Android SDK (`MainActivity.kt`)** sends `POST /api/v1/voice/start` with `Authorization: Bearer <mother_token>` and `preferred_language: "kn-IN"`.
2. **FastAPI (`main.py`)** creates the Voqalize session with `tts.language="kn-IN"`, `tts.voice="aurivox-1/rohan"`, `stt.languageTag="kn-IN"`, and passes `init.sakhie_token` to the Brain over the authenticated `/brain` WebSocket.
3. **Voqalize Runtime (`audira-multi`)** transcribes her utterance (even phonetic STT variants like `"iskan"` or `"ಇಸ್ಕಾನ್"` match `KNOWN_TEMPLES` in `travel_router.py`).
4. **Sakhie Brain (`brain.py` + `llm_router.py`)** emits `SpeechStart()`, calls Groq to classify `travel.temple_request`, and calls `POST /api/v1/travel/start` on FastAPI.
5. **FastAPI (`travel_router.py` + `actions_router.py`)** resolves *ISKCON Temple, Rajajinagar*, builds an official Uber deep link, logs `travel.requested` + `action.travel.open_uber` into `activity_events`, publishes SSE to the family dashboard, and queues the `travel.open_uber` action.
6. **Android Action Gateway** launches Uber with destination prefilled and displays the floating Sakhie bubble so Maa can return with one tap.
7. **Voqalize TTS (`aurivox-1/rohan`)** streams back the localized Kannada prompt from `travel_phrase("opening_uber_check_fare", "kn-IN")`: asking her to check the auto fare shown in Uber and tell Sakhie when she sees it.
8. **Exact fare readback & honesty**: when she says the fare (e.g. `"240 rupees"`), `extract_explicit_fare_inr()` locks onto the exact integer she spoke — never an LLM guess — records it with `source="user_reported"`, and asks in Kannada whether she wants to continue. `finally:` guarantees `SpeechEnd()` and saves both turns into `conversation_turns`.

> **What Voqalize does *not* do in Sakhie:** Voqalize does not inspect notifications, read SMS inboxes, launch Android apps, control YouTube/Uber, execute UPI transactions, or dial PSTN phone numbers. Android executes validated actions; FastAPI enforces consent, authorization, and safety boundaries.

---

## Sakhie Everywhere

Sakhie extends beyond its main screen through explicit, user-controlled Android mechanisms:

- **Floating Sakhie bubble (`FloatingBubbleService`)**: draggable overlay shown over **YouTube**, **Uber**, and **`app.open`** launches when `SYSTEM_ALERT_WINDOW` is granted. Never records audio continuously.
- **Quick Settings tile (`SakhieQuickSettingsTile`)**: official Android `TileService` (*"Talk to Sakhie"*).
- **Allowlisted app launching (`AppLaunchAction`)**: YouTube, WhatsApp, Spotify, YouTube Music, Camera, Settings, Clock, PhonePe, and Google Pay.
- **Return to Sakhie (`app.return_to_sakhie`)**: brings Sakhie back to the foreground and hides the floating bubble **without** requiring `AccessibilityService`.
- **Restricted opt-in `SakhieAccessibilityService`**: tracks only the foreground package name (`TYPE_WINDOW_STATE_CHANGED`) and refuses `scroll`/`click` inside password fields and financial packages (`com.phonepe.app`, `com.google.android.apps.nbu.paisa.user`, `net.one97.paytm`, `in.org.npci.upiapp`).
- **System-wide media keys (`MediaAction`)**: `play`, `pause`, `stop`, `next`, `previous`, and `volume_set`.

### Four distinct levels of cross-app capability

| Level | Example in Sakhie | Status |
|---|---|---|
| **1. Open an application** | *"Open PhonePe"*, *"Open Google Pay"*, *"Open WhatsApp"*, *"Open Camera"* | Implemented (PhonePe/GPay automated-tested; Uber/YouTube physically verified) |
| **2. Navigate to a destination** | YouTube direct autoplay (`vnd.youtube:<id>`); Uber prefilled deep link (`https://m.uber.com/ul/?...`) | Implemented & physically verified on iQOO |
| **3. Perform a user-confirmed action** | Confirming a reported Uber fare, saving a memory candidate, cancelling a travel request | Implemented & physically verified on iQOO |
| **4. Automate a financial transaction** | Sending money via UPI, entering PIN/OTP, confirming payment or booking | **Deliberately prohibited** |

---

## When a notification becomes a threat

Sakhie's scam-protection pipeline (`services/api/safety_engine.py`, `safety_router.py`, `SakhieNotificationListener.kt`) follows a **privacy-first, deterministic-floor** design:

1. **Opt-in notification access** (`NotificationListenerService`) — Maa explicitly enables *Sakhie Safety Listener* in Android Settings. Sakhie **does not request `READ_SMS` or `RECEIVE_SMS`**.
2. **On-device pre-filter and redaction** — benign notifications are ignored locally. Before any suspicious snippet leaves the phone, 4–8 digit OTP-like codes and 9–16 digit account-like numbers are replaced with `[REDACTED_CODE]` and `[REDACTED_NUMBER]`.
3. **Deterministic risk rules (hard floor)** — classifies `low` / `medium` / `high` / `critical` across suspicious `.apk` attachments, unknown-source install requests, shortened/lookalike URLs, fake KYC and account-blocking threats, lottery/prize lures, refund/UPI collect scams, fake customer-care numbers, urgency/coercion, and OTP/PIN requests.
4. **Honest provenance** — when only a notification text or filename is available for an `.apk`, Sakhie explicitly states the APK binary was **not scanned**.
5. **Optional contextual LLM enrichment** — Groq analyzes only the already-redacted snippet and can raise (never lower) the deterministic risk level.
6. **Follow-up conversation engine** — when Maa opens Sakhie, the Brain delivers the urgent warning *first* via streaming `SpeechChunk`s, then asks concise, single-question follow-ups (never asking for an OTP, PIN, or password).
7. **Live dashboard alerts** — incidents are persisted in `safety_alerts` (migration `0008_gate4b_safety_and_calling`), pushed via SSE to `/dashboard/safety`, and gated by `safety_alert_sharing` consent.

Sakhie **warns and assists** — it never guarantees detection of every scam, never deletes messages, never opens suspicious links or APKs, and never acts on banking apps.

---

## A reminder that can reach her phone

Reminders stay strictly **son/daughter-managed** on the web dashboard. Maa never sees reminder creation or management controls in her Android app.

### Local delivery architecture (works when the UI is closed)

- **Backend source of truth**: FastAPI persists scheduled reminders in PostgreSQL (`reminders` + `reminder_events`).
- **Android `ReminderScheduler`**: schedules each active reminder locally with `AlarmManager.setExactAndAllowWhileIdle(...)`, falling back gracefully to `setAndAllowWhileIdle(...)` if exact-alarm permission is not granted.
- **`ReminderAlarmReceiver`**: posts an accessible notification with **"I have done it"**, **"Remind again"**, and **"Couldn't do it"**, plus optional local `TextToSpeech` playback.
- **`ReminderActionReceiver`**: posts the mother's explicit button response to FastAPI without needing the Compose screen open or auto-starting the microphone.
- **`ReminderBootReceiver`**: reconciles persisted schedules on `BOOT_COMPLETED`, `TIMEZONE_CHANGED`, and `TIME_CHANGED`.

*(Android note: local reminders cannot fire after the user force-stops the app, revokes notification/alarm permissions, or aggressive OEM battery management kills the process.)*

### Honest reminder states

| State | Meaning |
|---|---|
| **Delivered** | A reminder notification or voice prompt was presented. **Does not prove Maa heard it or took medicine.** |
| **Acknowledged** | Maa explicitly responded (verbally or via notification button). |
| **Completed** | Recorded only when an explicit supported acknowledgement/completion event is received — never inferred from delivery. |

### Optional outbound calling-agent foundation

Voqalize runs **in-app WebRTC voice sessions** — it does **not** directly dial Indian PSTN phone numbers. To prepare for optional escalation calls without faking capability, Gate 4B implements:

- A provider-independent **`TelephonyProvider`** interface (`services/api/telephony.py`).
- **`SimulatedTelephonyProvider`** (clearly tagged `is_simulation: true`) for automated tests only.
- **`reminder_escalation_policies`** and **`reminder_call_attempts`** tables enforcing explicit mother `calling_consent`, `opted_out`, quiet hours (`Asia/Kolkata` aware), retry limits, and webhook idempotency.
- **Answering a call never acknowledges a reminder** — only an explicit response (`done`, `remind_later`, `cannot_now`) updates reminder state.
- **Current production status**: **`SAKHIE_TELEPHONY_PROVIDER=disabled`**. No real telephony provider account, credentials, or DLT/consent compliance approval are connected yet.

---

## Built on a real phone, not just a simulator

Verified physical test device: **iQOO Z9 5G — Model `I2302` / `I2302T`** (ADB serial `10BE7C2JB4000E3`).

### Current verification matrix

| Component | Status | Evidence |
|---|---|---|
| **FastAPI (`services/api`)** | **16 passed, 0 failed** | `python -m pytest -v` (Gate 0, 2, 3, 4, 4A, 4B, travel & manual fare handoff suites) |
| **Agent Brain (`services/agent-brain`)** | **8 passed, 0 failed** | `python -m pytest -v` (multilingual intents, Gate 4A/4B prompts, lifecycle hooks, fare extraction, memory, greeting) |
| **Family Dashboard (`apps/family-web`)** | **Lint 0 errors · Build passed** | `npm run lint` + `npm run build` (`15/15` static routes, Next.js `16.5.3`) |
| **Database (`PostgreSQL 16`, port `5433`)** | **`0008_gate4b_safety_and_calling (head)`** | `alembic upgrade head` verified live |
| **Redis (`7.4.12`, port `6379`)** | **Healthy** | `GET /api/v1/health` → `{"api":"healthy","database":"healthy","redis":"healthy"}` |
| **Android APK (`apps/mother-android`)** | **`BUILD SUCCESSFUL in 2m 2s`** | `:app:assembleDebug` (latest Gate 4B build) |
| **Physical iQOO — Gate 0 / 2 / 3 / 4 / 4A** | **Physically verified** | Live voice (`aurivox-1/rohan`), QR pairing, reminder acknowledgement, Kannada YouTube autoplay (`WtfX3-bF0-A`), Uber handoff (`travel.open_uber` → `completed`), verbal fare saved (`599` INR, `user_reported`), verbal cancel (`CANCELLED`), floating bubble over Uber, `app.return_to_sakhie` (`completed`) |
| **Physical iQOO — Gate 4B** | **Pending USB reconnect** | Automated tests and APK build passed; physical verification of `NotificationListenerService`, PhonePe/GPay launch, and `AlarmManager` reminder while closed awaits reconnecting `10BE7C2JB4000E3` |

*(Known Android OS note: on iQOO/OriginOS, background battery optimization may suspend Sakhie when YouTube takes foreground audio focus. Tapping the floating Sakhie bubble or **"Back to App"** notification stops YouTube and returns cleanly; setting Battery Usage to **Unrestricted** prevents background suspension.)*

---

## The engineering behind Sakhie

### Live Cloud Architecture

```mermaid
flowchart TB
  subgraph Phone["Maa's Android Phone (Kotlin + Compose)"]
    UI["Warm Ivory UI\n(EN · KN · HI)"]
    VSDK["Voqalize Android SDK\n0.1.0-beta.1 (WebRTC)"]
    ALM["AlarmManager + goAsync() TTS\n(ReminderScheduler / Receiver)"]
    GW["Action Gateway\n(YouTube · Uber · Bubble · Safe App Open)"]
    NL["Opt-in NotificationListener\n(On-device OTP Redaction)"]
  end

  subgraph Voqalize["Voqalize Cloud Runtime"]
    VRTC["WebRTC Media & Signaling\n(Cellular UDP · Barge-in)"]
    STT["STT: audira-multi\n(en-IN · kn · hi)"]
    TTS["TTS: aurivox-1/rohan\n(Selected Language)"]
  end

  subgraph BrainSvc["Sakhie Agent Brain · Render Docker\nhttps://communityx-d5hv.onrender.com"]
    WS["Authenticated /brain WebSocket\n(voqalize-agent-sdk 0.18.0)"]
    GUARD["Deterministic Safety First\n(Medication · Scam · OTP Redaction)"]
    LLM["Groq Intent Router\n(openai/gpt-oss-20b)"]
    STATE["Session State + Redis Store\n(IdleConfig 45s · try/finally SpeechEnd)"]
  end

  subgraph API["Sakhie FastAPI Backend · Render Docker\nhttps://communityx-2.onrender.com"]
    FAST["REST + SSE Hub\n(Auth · Consent · Audit · CORS)"]
    DB[("PostgreSQL 16\nAlembic 0001–0010")]
    REDIS[("Redis 7\nOptional Shared State")]
  end

  subgraph Web["Family Dashboard · Vercel\nhttps://community-x-1kq6-indol.vercel.app"]
    NEXT["Next.js 16 App Router\nOverview · Reminders · Memories · Chats · Activity · Safety"]
  end

  UI -->|"Tap Talk (Bearer Token)"| FAST
  UI <--> VSDK
  VSDK <--> VRTC
  VRTC --> STT --> WS
  WS --> GUARD --> LLM --> STATE
  WS --> TTS --> VRTC
  WS <-->|"Per-session sakhie_token"| FAST
  FAST <--> DB
  FAST <--> REDIS
  FAST -->|"Live SSE Stream"| NEXT
  NEXT -->|"HTTPS REST"| FAST
  FAST -->|"Authorized Actions Poll"| GW
  ALM -->|"Localized Voice + Notification"| UI
  NL -->|"Redacted Text"| FAST
```

### Real-Time Voice & Action Pipeline

```mermaid
flowchart LR
  S1["1. Maa speaks\n(Explicit tap)"] --> S2["2. Android SDK\n(Voqalize)"]
  S2 --> S3["3. WebRTC session\n(Voqalize)"]
  S3 --> S4["4. Speech to text\n(Voqalize)"]
  S4 --> S5["5. Brain + LLM\n(Sakhie)"]
  S5 --> S6["6. Safety check + 'yes'\n(Sakhie)"]
  S6 --> S7["7. Action on phone/API\n(Sakhie)"]
  S7 --> S8["8. Text to speech\n(Voqalize)"]
  S8 --> S9["9. Maa hears reply\n(Selected lang)"]
```

| Stage | Owner | Implementation |
|---|---|---|
| `1. Maa speaks` | Sakhie (Android) | Starts only on explicit tap (main button or Quick Settings tile); no always-listening mic |
| `2. Android SDK` | **Voqalize** | `voqalize-android-sdk:0.1.0-beta.1` handles mic capture, mute, and clean disconnect |
| `3. WebRTC session` | **Voqalize** | Two-way WebRTC audio over cellular UDP with barge-in interruption |
| `4. Speech to text` | **Voqalize** | `audira-multi` multilingual recognition (`en-IN`, `kn`, `hi`, `patience=7`) |
| `5. Brain + LLM` | **Sakhie** | Self-hosted Python `voqalize-agent-sdk 0.18.0` + Groq `openai/gpt-oss-20b` router |
| `6. Safety check + "yes"` | **Sakhie** | Deterministic medication, scam, OTP, and consent checks before any LLM reply or action |
| `7. Action on phone/API` | **Sakhie** | FastAPI authorization + `activity_events` + Android Action Gateway allowlisted intents |
| `8. Text to speech` | **Voqalize** | `aurivox-1/rohan` streamed back in Maa's chosen language (`SpeechStart` → `SpeechChunk` → `SpeechEnd`) |
| `9. Maa hears reply` | Sakhie (Android) | Clear spoken response; turns persist to `conversation_turns` and emit live SSE updates |

### Live Deployments

| Service | Host | URL | Health / Entrypoint |
|---|---|---|---|
| **Family Web Dashboard** | Vercel | `https://community-x-1kq6-indol.vercel.app` | Next.js 16 App Router |
| **FastAPI Backend (`sakhie-api`)** | Render Docker | `https://communityx-2.onrender.com` | `/health` (runs `alembic upgrade head`) |
| **Agent Brain (`sakhie-agent-brain`)** | Render Docker | `https://communityx-d5hv.onrender.com` | `/health/live`, `/health/ready`, `/health/providers`, `wss://.../brain` |
| **Mother Android App** | Physical Device | Installed APK (`com.sakhie.mother`) | Built with `-PSAKHIE_API_BASE_URL=https://communityx-2.onrender.com` |

### Core Subsystem Pipelines

| Subsystem | Pipeline & Safety Guarantees |
|---|---|
| **QR Pairing & Per-Session Token** | Son dashboard generates single-use QR → Android redeems via `POST /api/v1/pairing/redeem-qr` → stores `mother_token` + `api_base_url` → forwards `Authorization: Bearer` on `/api/v1/voice/start` → FastAPI passes `init.sakhie_token` to the Brain for that session (no manual env token copy-paste). |
| **Medicine Reminders & Dosage Safety** | Optional prescription-confirmed fields (`medicine_name`, `prescribed_dosage`, `tablet_quantity`, `meal_timing`, `prescription_confirmed`). `GET /api/v1/reminders/medication-instructions` returns `confirmed` / `missing` / `conflicting` / `ambiguous`. Deterministic check runs **before** Groq so the LLM never guesses dosage. Strict separation of `reminder.delivered`, `reminder.acknowledged`, and `reminder.medicine_taken`. Android `ReminderScheduler` fires overdue reminders promptly; `ReminderAlarmReceiver` uses `goAsync()` + strong `TextToSpeech` ref in Maa's selected language. |
| **Temple Travel & Manual Uber Fare Handoff** | State machine (`DESTINATION_REQUIRED` → `LOCATION_RESOLUTION` → `UBER_HANDOFF_WAITING_FARE` → `AWAITING_CONFIRMATION` → `UBER_HANDOFF_BOOKING` → `USER_REPORTED_BOOKED` / `CANCELLED`). Prefers `extract_explicit_fare_inr()` from Maa's exact spoken number over LLM guesses. All prompts localized in `en-IN` / `kn-IN` / `hi-IN`. Emits `activity_events` at every step; never claims provider-verified booking. |
| **Long-Term Memory Pipeline** | Candidate extracted → `_normalize_memory_category()` maps variants to valid `MemoryCategory` literals → stored as `pending` → explicit verbal confirmation required → `confirmed` memory saved with audit event and honest duplicate/error replies. |
| **Activity & Conversations** | `POST /api/v1/conversations/turns` emits `voice.conversation_started` + SSE `conversation.turn`; `actions_router.py` and `travel_router.py` emit `activity_events` for app opens, music playback, and Uber steps; `GET /conversations` matches `kn`/`hi`/`en` prefixes against `kn-IN`/`hi-IN`/`en-IN`. |
| **Scam Protection & Financial Safety** | Opt-in `NotificationListenerService` with on-device OTP/account redaction (zero `READ_SMS`/`RECEIVE_SMS`), deterministic risk analysis, follow-up voice questions, and hard backend + Android blocks on automated PhonePe/GPay payments, PINs, or OTP entry. |

### Technology Stack

| Layer | Technologies Confirmed in Repo |
|---|---|
| **Mother Android App** | Kotlin, Jetpack Compose (`compose-bom:2024.12.01`), Material 3, Android SDK (`minSdk 26`, `targetSdk 36`), OkHttp `4.12.0`, ML Kit Code Scanner `16.1.0`, `AlarmManager`, `NotificationListenerService`, `AccessibilityService`, `TileService`, `TextToSpeech` |
| **Voice Runtime & Brain** | Voqalize Android SDK `0.1.0-beta.1` (WebRTC), Voqalize Python Agents SDK `0.18.0` (Cortex), Python `3.12`, Groq (`openai/gpt-oss-20b`), `httpx 0.28.1` |
| **Backend & Data** | FastAPI `0.115.6`, Uvicorn `0.34.0`, SQLAlchemy `2.0.36`, Alembic `1.14.0` (`0001`–`0010`), PostgreSQL 16 (`psycopg 3.2.3`), Redis 7 (`redis 5.2.1`), Server-Sent Events (SSE) |
| **Family Dashboard** | Next.js `16.5.3`, React `19.3.1`, TypeScript `5`, Tailwind CSS `4.3.3`, `motion`, `lucide-react`, `qrcode.react` |
| **Infrastructure** | Render Docker (`render.yaml`), Vercel (`apps/family-web`), Docker Compose (`infrastructure/docker-compose.yml`) |

### Key engineering challenges solved

- **Voice reliability vs. reasoning separation**: keeping WebRTC transport, turn-taking, acknowledgements, and idle prompts inside Voqalize while running intent routing, safety rules, and backend calls in our self-hosted Brain.
- **Per-session voice & STT tuning**: enforcing `tts.voice="aurivox-1/rohan"` and `stt.model="audira-multi"` (`["en-IN", "kn", "hi"]`, `patience=7`), plus phonetic `ISKCON` STT variants (`iskan`, `iskon`, `iscon`, `ಇಸ್ಕಾನ್`, `इस्कॉन`, `इस्कन`) so real speech errors don't break navigation.
- **Cloud PostgreSQL URL normalization**: automatically normalizing Render's `postgres://` / `postgresql://` scheme to `postgresql+psycopg://` in `db.py` and `alembic/env.py`.
- **Session expiry & token safety**: DB-backed `AuthSession` tokens forwarded per session across Android, Brain, and FastAPI without manual env-var pasting.
- **Honest Uber handoff without API credentials**: persisting `user_reported` fare provenance separately from official API estimates (`UBER_SERVER_TOKEN`) and never marking self-reported outcomes as provider-verified `BOOKED`.
- **Android background reality**: using `AlarmManager` + `goAsync()` TTS + boot/timezone receivers for reminders, `FloatingBubbleService` for cross-app return, and `app.return_to_sakhie` so returning from Uber works even without AccessibilityService.
- **Privacy & policy-aligned scam checks**: opting into `NotificationListenerService` with on-device OTP/number redaction instead of invasive `READ_SMS`/`RECEIVE_SMS`.

---

## Trust is part of the architecture

- **Mother-owned consent** (`consent_preferences`): controls transcript sharing, activity sharing, reminder status sharing, safety alert sharing, memory sharing, and calling consent — enforced on FastAPI endpoints, not just hidden in the UI.
- **Scoped relationship authorization**: a son or daughter can access only mothers with an accepted family pairing.
- **Sensitive data redaction**: 4–8 digit OTP-like codes and 9–16 digit account numbers are redacted before persistence or LLM calls.
- **Audit logging**: privileged actions, consent changes, memory updates, travel events, and safety incidents are recorded in `audit_events`.
- **Memory confirmation**: memories require explicit confirmation before becoming active; contradictions are flagged rather than silently overwritten.
- **What Sakhie deliberately does *not* do**:
  - No continuous covert microphone listening or hidden camera/screen monitoring.
  - No `READ_SMS` / `RECEIVE_SMS` inbox scraping.
  - No automatic APK installs, link opening, message deletion, or replies.
  - No automated UPI payments, transfers, PIN entry, OTP entry, or banking automation.
  - No medical diagnosis, prescriptions, or dosage changes.
  - No impersonation of family members in reminder calls.
  - No fabricated fares, bookings, scan results, or call outcomes.

---

## Experience Sakhie

### Repository layout

- `apps/mother-android/` — Kotlin + Jetpack Compose mother app
- `apps/family-web/` — Next.js + TypeScript family dashboard
- `services/api/` — FastAPI backend, SQLAlchemy 2 models, Alembic migrations (`0001`–`0008`)
- `services/agent-brain/` — Self-hosted Voqalize Cortex Brain + Groq multilingual router
- `infrastructure/` — Docker Compose for PostgreSQL 16 and Redis 7
- `docs/` — [status](docs/status.md), [Gate 4A](docs/gate4a-sakhie-everywhere.md), [Gate 4B](docs/gate4b-implementation.md), [API](docs/api.md), [memory](docs/memory.md), [actions](docs/actions.md), [reminders](docs/reminders.md), [consent & auth](docs/consent-and-auth.md), [Voqalize](docs/integrations/voqalize.md), [security](docs/security/SECURITY.md)

### Screenshots to capture

*(No fabricated or stock images are included. Real screenshots have not yet been committed to the repository; capture and add these from the physical iQOO and dashboard:)*

- Mother Android home screen (warm ivory single-screen voice button)
- Floating Sakhie bubble visible over YouTube and Uber
- Uber manual fare return banner
- Opt-in Notification Access warning notification (simulated scam)
- Scheduled reminder notification with 3 response buttons
- Family dashboard Overview, Reminders (with Escalation Policy), and Safety Centre

### Environment variables (`.env`)

Copy [`.env.example`](.env.example) to `.env` and populate your own local values (never commit `.env`):

```env
VOQALIZE_AGENT_ID=
VOQALIZE_SECRET_KEY=
VOQALIZE_AGENT_SECRET=
VOQALIZE_CORTEX_URL=
DATABASE_URL=postgresql+psycopg://sakhie:sakhie@127.0.0.1:5433/sakhie
REDIS_URL=redis://127.0.0.1:6379/0
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-20b
UBER_SERVER_TOKEN=
SAKHIE_TELEPHONY_PROVIDER=disabled
```

### Run locally (Windows PowerShell)

```powershell
# 1. Start PostgreSQL (5433) and Redis (6379)
$env:POSTGRES_HOST_PORT = "5433"
$env:REDIS_HOST_PORT = "6379"
docker compose -f infrastructure/docker-compose.yml up -d

# 2. Apply migrations
cd services/api
$env:DATABASE_URL = "postgresql+psycopg://sakhie:sakhie@127.0.0.1:5433/sakhie"
..\..\.venv\Scripts\alembic.exe upgrade head

# 3. Start FastAPI backend (port 8001)
$env:REDIS_URL = "redis://127.0.0.1:6379/0"
..\..\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001

# 4. Start Voqalize Cortex Agent Brain (new terminal)
cd services/agent-brain
..\..\.venv\Scripts\python.exe run_brain.py

# 5. Start Family Dashboard (new terminal)
cd apps/family-web
npm install
npm run dev
```

### Build Android APK

```powershell
.\.gradle-runtime\gradle-8.11.1\bin\gradle.bat `
  -p apps/mother-android :app:assembleDebug -PSAKHIE_API_BASE_URL=http://127.0.0.1:8001
```

### Run tests & checks

```powershell
# FastAPI tests
cd services/api
..\..\.venv\Scripts\python.exe -m pytest -v

# Agent Brain tests
cd ../agent-brain
..\..\.venv\Scripts\python.exe -m pytest -v

# Family Dashboard lint & production build
cd ../../apps/family-web
npm run lint
npm run build
```

---

## What's next

- **Completed (implemented & automated-tested)**: Gate 0 voice pipeline, Gate 2 QR pairing & son-managed reminders, Gate 3 mother-owned memory, Gate 4 multilingual actions & YouTube autoplay, Gate 4A Sakhie Everywhere & manual Uber fare handoff, and Gate 4B scam engine, deep Voqalize lifecycle/streaming, opt-in `NotificationListenerService`, PhonePe/GPay safe launch with accessibility block, `AlarmManager` reminders, and calling-agent foundation.
- **Physically verified (iQOO `10BE7C2JB4000E3`)**: Gates 0, 2, 3, 4, and 4A (including manual Uber fare handoff, floating bubble, `app.return_to_sakhie`, and Kannada YouTube autoplay).
- **Pending verification**: Physical iQOO verification of Gate 4B (opt-in notification listener on simulated scam, PhonePe/GPay launch, and `AlarmManager` reminder firing while Sakhie is closed/swiped from recents).
- **Planned (not yet implemented)**: Connecting an approved Indian PSTN telephony provider with DLT/consent compliance to replace `SimulatedTelephonyProvider`, optional Uber Price Estimates API when `UBER_SERVER_TOKEN` is provisioned, FCM push backup for reminder sync, and capturing committed screenshots/demo video.

---

## References

- HelpAge India — *WEAAD 2024 Press Release* (digital access survey of 5,169 older people across 20 cities in 10 states): https://www.helpageindia.org/news/weaad-2024-press-release/
- Voqalize Documentation — [How It Works](https://docs.voqalize.com/how-it-works/) · [Mobile SDK](https://docs.voqalize.com/build/mobile/) · [Voice & Language](https://docs.voqalize.com/build/voice-and-language/) · [Brain](https://docs.voqalize.com/build/brain/) · [Speaking](https://docs.voqalize.com/build/brain/speaking/) · [Testing](https://docs.voqalize.com/build/testing/)
- Project documentation: [docs/status.md](docs/status.md) · [docs/gate4a-sakhie-everywhere.md](docs/gate4a-sakhie-everywhere.md) · [docs/gate4b-implementation.md](docs/gate4b-implementation.md) · [docs/security/SECURITY.md](docs/security/SECURITY.md)

---

*Built so the next time her phone rings, there is something warm to talk about — like the new leaves on the tulsi.*
