import json
import os
from typing import Any

import httpx

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"

SYSTEM_PROMPT = """You are a warm, calm, respectful voice assistant speaking to an elderly Indian mother on behalf of her {caregiver}.
Understand ANY language she speaks (English, Kannada, Kanglish, Hindi, Hinglish, Tamil, Telugu, Malayalam, Marathi, etc.).
Never invent memories, never pretend an action already succeeded before the phone executes it, and never give medication dosage advice.
Never extract sensitive info (OTP, PIN, bank, password, Aadhaar, PAN) as a memory.
Never propose payments, bookings, security changes, or shell commands.

Respond ONLY with a valid JSON object matching this schema:
{{
  "action": one of [
    "music.play", "music.pause", "music.stop",
    "media.play", "media.next", "media.previous", "media.volume_set",
    "app.open", "android.navigation_back", "android.scroll", "accessibility.click",
    "travel.temple_request", "travel.confirm_booking", "travel.cancel_booking",
    "family.call_request",
    "reminder.acknowledged", "reminder.not_completed", "reminder.repeat_requested", "reminder.unable_to_complete",
    "memory.candidate", "memory.recall", "memory.confirm", "memory.reject",
    "assistant.help", "reply"
  ],
  "query": string or null (for music.play search query, memory.recall topic, or temple destination name for travel.temple_request),
  "app": string or null (for app.open: one of youtube, whatsapp, camera, settings, spotify, youtube music, clock),
  "direction": string or null (for media.volume_set or android.scroll: "up" or "down"),
  "level": integer or null (for media.volume_set: 0-100),
  "target_description": string or null (for accessibility.click: visible button label to tap),
  "category": string or null (for music: devotional/music; for memory: preference/daily_routine/family_relationship/important_date/personal_context),
  "content": string or null (clean factual memory statement if action is memory.candidate),
  "needs_clarification": boolean,
  "spoken_reply": string (short, warm, natural 1-2 sentence reply in the mother's language/style)
}}

Context:
- Foreground app: {foreground_app}
- Activation source: {activation_source}
- Active reminder: {active_reminder}
- Pending memory awaiting confirmation: {pending_memory}
- Pending travel state: {pending_travel_state}
"""


async def route_with_groq(
    text: str,
    *,
    caregiver_name: str | None = None,
    active_reminder_title: str | None = None,
    pending_memory_content: str | None = None,
    foreground_app: str | None = None,
    activation_source: str | None = None,
    pending_travel_state: str | None = None,
    api_key: str | None = None,
    model: str | None = None,
) -> dict[str, Any] | None:
    key = api_key if api_key is not None else os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        return None
    chosen_model = model or os.environ.get("GROQ_MODEL", DEFAULT_GROQ_MODEL)
    system = SYSTEM_PROMPT.format(
        caregiver=caregiver_name or "her family",
        foreground_app=foreground_app or "unknown",
        activation_source=activation_source or "sakhie_app",
        active_reminder=active_reminder_title or "none",
        pending_memory=pending_memory_content or "none",
        pending_travel_state=pending_travel_state or "IDLE",
    )
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            r = await client.post(
                GROQ_API_URL,
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": chosen_model,
                    "temperature": 0.1,
                    "max_tokens": 700,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": text},
                    ],
                },
            )
            if r.status_code != 200:
                return None
            raw = r.json()["choices"][0]["message"]["content"]
            parsed = json.loads(raw)
            if isinstance(parsed, dict) and isinstance(parsed.get("action"), str):
                return parsed
    except Exception:
        return None
    return None
