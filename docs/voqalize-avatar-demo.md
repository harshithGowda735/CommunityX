# Sakhie — Voqalize Realistic Avatar Integration (`Maga`)

Branch: `feature/voqalize-avatar-demo` (branched from `origin/main` at `93b8685`; `main` untouched).

## 1. Verified Voqalize SDK & Character Catalog

Inspected directly against Maven Central, the downloaded AAR (`javap`), and `GET https://app.voqalize.com/api/v1/catalog.get`:

| Component | Exact Package / Version | Role |
|---|---|---|
| Core voice client | `com.voqalize:voqalize-android:0.1.0-beta.1` | WebRTC audio session, `VoqalizeEvent` stream (`Ready`, `UserStartedSpeaking`, `UserStoppedSpeaking`, `AgentStartedSpeaking`, `AgentStoppedSpeaking`, `AgentInterrupted`, `AgentStateChanged`, `Disconnected`, `Error`), `AvatarLink` |
| Native avatar renderer | `com.voqalize:voqalize-avatar:0.1.0-beta.1` | `com.voqalize.avatar.AvatarView(context, client, "rohan")`, `AvatarView.preload(context, "rohan")`, `onDrawing`, `onFailed`, `destroy()`, `status()` |
| Avatar character | `rohan` (`catalog.get` `avatar_package: 0.9.5`) | Indian male (age 25–32), short hair, facial hair, smart-casual, measured calm movement, matches `suggested_voices: ["aurivox-1/rohan"]`, supports `en`, `kn`, `hi`, `bn`, `gu`, `ml`, `mr`, `or`, `pa`, `ta`, `te` |
| Voice | `aurivox-1/rohan` | Existing Sakhie voice preserved unchanged |
| STT | `audira-multi` | Existing multilingual STT preserved unchanged |

> **Why there is no second audio stream or fake lip-sync:** `AvatarView` receives synchronized visemes, gestures, and session state directly over the existing WebRTC data channel from `VoqalizeClient`.

## 2. Visual Identity (`Maga`)

- Live Android session: Voqalize native animated character **`rohan`** (matches `aurivox-1/rohan` voice).
- Android offline/loading/fallback portrait & Web Dashboard preview: photorealistic portrait of Maga (`apps/mother-android/app/src/main/res/drawable/maga_avatar.jpg` and `apps/family-web/public/maga-avatar.jpg`) — warm 25-year-old Indian man in a soft sage-green cotton mandarin-collar shirt against Sakhie's warm ivory background (`#F7F6F0`).

## 3. Android Integration

Files:
- `apps/mother-android/app/build.gradle.kts` — added `com.voqalize:voqalize-avatar:0.1.0-beta.1`.
- `apps/mother-android/app/src/main/java/com/sakhie/mother/MagaAvatarPanel.kt` — wraps `AvatarView(ctx, voiceClient, "rohan")` in Compose `AndroidView`, handles `onDrawing` / `onFailed`, disposes cleanly with `activeView?.destroy()`, and falls back to `R.drawable.maga_avatar` when offline, loading, or if rendering fails.
- `apps/mother-android/app/src/main/java/com/sakhie/mother/MainActivity.kt` — preloads `rohan` on launch & after call end, collects real `VoqalizeEvent` callbacks to drive `MagaAvatarState` (`IDLE`, `LISTENING`, `THINKING`, `SPEAKING`, `INTERRUPTED`, `DISCONNECTED`), preserves existing voice pipeline, language selector, reminders, actions, and session handling.

## 4. Web Dashboard Integration

Files:
- `apps/family-web/src/components/MeetMagaCard.tsx` — **"Meet Maga — Maa's AI Companion"** phone-frame preview on `/dashboard` showing the same Maga visual identity, real `last_voice_session` language/status when connected, clearly labelled **Offline preview** when disconnected (never fabricates live conversations), consent boundary notice, and interactive Idle/Listening/Thinking/Speaking UI state preview (no second voice session).
- `apps/family-web/src/app/dashboard/page.tsx` — renders `<MeetMagaCard />` using real `DashboardSummary` data.

## 5. Demo Recording Script & Checklist

1. Launch Sakhie on iQOO Z9 5G (`10BE7C2JB4000E3`) with **ಕನ್ನಡ (Kannada)** selected.
2. Confirm Maga portrait shows in `Ready` / `Offline` state (preloaded).
3. Tap **Talk to Harshith** and confirm status chip switches from `Loading…` to **`Live lip-sync`** once `AvatarView.onDrawing` fires.
4. Say: **"Maga, hegiddiya?"** — verify avatar transitions `Listening` → `Thinking…` → `Speaking`.
5. Confirm Maga responds in Kannada and mouth movement synchronizes with the actual audio output.
6. Interrupt Maga mid-sentence with another question — verify `AgentInterrupted` stops speaking state and returns to `Listening`.
7. Switch to **हिंदी (Hindi)** and **English** and repeat one short turn each.
8. Open the Family Dashboard (`/dashboard`) and show **"Meet Maga — Maa's AI Companion"** alongside the live session status, reminders, memories, and conversations.

## 6. Known Limitations

- The web dashboard shows a consistent Maga **preview** driven by existing REST/SSE metadata — it does not run a second WebRTC call or live video stream in the browser.
- Initial `AvatarView` frame depends on Voqalize character asset download/initialization; `AvatarView.preload(context, "rohan")` minimizes first-call delay, and `R.drawable.maga_avatar` covers loading/failure states.
