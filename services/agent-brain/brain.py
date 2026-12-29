import os
import uuid
from typing import Any

import httpx
from voqalize.sdk import Brain, SpeechChunk, SpeechEnd, SpeechStart, serve
from voqalize.sdk.wire import Config, SttConfig, TtsConfig


def classify_reminder_response(text: str) -> str | None:
    """Map mother's spoken utterance to a structured reminder event type.

    Never returns reminder.acknowledged automatically on delivery; only on
    explicit acknowledgement wording from the mother.
    """
    normalized = text.strip().lower()
    if any(p in normalized for p in ("repeat", "say that again", "say again", "pardon", "again please")):
        return "reminder.repeat_requested"
    if any(p in normalized for p in ("cannot", "can't", "unable", "not able", "couldn't")):
        return "reminder.unable_to_complete"
    if any(p in normalized for p in ("not yet", "haven't", "have not", "didn't", "did not", "not done", "not completed")):
        return "reminder.not_completed"
    if any(p in normalized for p in ("done", "completed", "finished", "i took it", "i drank", "i ate", "yes i did", "acknowledged", "okay done")):
        return "reminder.acknowledged"
    return None


class ReminderBackendClient:
    """Optional client connecting the Cortex Brain to FastAPI Gate 2 APIs."""

    def __init__(self, base_url: str | None = None, token: str | None = None) -> None:
        self.base_url = (base_url or os.environ.get("SAKHIE_API_BASE_URL") or "").rstrip("/")
        self.token = token or os.environ.get("SAKHIE_BRAIN_TOKEN") or ""

    @property
    def enabled(self) -> bool:
        return bool(self.base_url and self.token)

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}

    async def fetch_caregiver_name(self, mother_id: str) -> str | None:
        if not self.enabled or not mother_id:
            return None
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.get(
                    f"{self.base_url}/api/v1/mothers/{mother_id}/caregiver",
                    headers=self._headers(),
                )
                if r.status_code == 200:
                    cg = r.json().get("caregiver")
                    if cg and cg.get("display_name"):
                        return str(cg["display_name"])
        except Exception:
            return None
        return None

    async def fetch_due_reminders(self, mother_id: str) -> list[dict[str, Any]]:
        if not self.enabled or not mother_id:
            return []
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.get(
                    f"{self.base_url}/api/v1/reminders/due",
                    params={"mother_id": mother_id},
                    headers=self._headers(),
                )
                return r.json() if r.status_code == 200 else []
        except Exception:
            return []

    async def emit_event(
        self,
        reminder_id: str,
        event_type: str,
        *,
        note: str | None = None,
        idempotency_key: str | None = None,
    ) -> bool:
        if not self.enabled or not reminder_id:
            return False
        payload: dict[str, Any] = {
            "event_type": event_type,
            "note": note,
            "idempotency_key": idempotency_key or f"{reminder_id}:{event_type}:{uuid.uuid4()}",
        }
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.post(
                    f"{self.base_url}/api/v1/reminders/{reminder_id}/events",
                    json=payload,
                    headers=self._headers(),
                )
                return r.status_code == 200
        except Exception:
            return False


class SakhieBrain(Brain):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.backend = ReminderBackendClient()
        self._active_reminder: dict[str, Any] | None = None
        self._caregiver_name: str | None = None

    async def on_session_start(self, session):
        await session.configure(
            Config(
                stt=SttConfig(languages=["en-IN"], patience=7),
                tts=TtsConfig(language="en-IN", voice="aurivox-1/rohan"),
            )
        )
        init = getattr(session, "init", None) or {}
        mother_id = init.get("mother_id") if isinstance(init, dict) else None
        if isinstance(init, dict) and init.get("caregiver_name"):
            self._caregiver_name = str(init["caregiver_name"])
        if mother_id:
            if not self._caregiver_name:
                self._caregiver_name = await self.backend.fetch_caregiver_name(str(mother_id))
            due = await self.backend.fetch_due_reminders(str(mother_id))
            if due:
                self._active_reminder = due[0]
                await self.backend.emit_event(
                    str(due[0]["id"]),
                    "reminder.delivered",
                    note=f"Delivered at session greeting on behalf of {self._caregiver_name or 'family'}",
                    idempotency_key=f"delivered:{due[0]['id']}:{getattr(session, 'session_id', uuid.uuid4())}",
                )

    async def greet(self, session):
        caller = self._caregiver_name
        if self._active_reminder:
            title = self._active_reminder.get("title", "your reminder")
            desc = self._active_reminder.get("description") or ""
            detail = f" {desc}" if desc else ""
            if caller:
                return (
                    f"Namaskara Amma... This is {caller} calling to remind you: {title}.{detail} "
                    "Please let me know when you have completed it, or ask me to repeat it."
                )
            return (
                f"Namaskara Amma... I have a gentle reminder for you: {title}.{detail} "
                "Please let me know when you have completed it, or ask me to repeat it."
            )
        if caller:
            return f"Namaskara Amma... I am here with you for {caller}. How are you doing today?"
        return "Namaskara Amma... How are you doing today?"

    async def on_user_message(self, session, message):
        yield SpeechStart()
        who = self._caregiver_name or "your family"
        if self._active_reminder:
            event_type = classify_reminder_response(message.text)
            if event_type:
                reminder_id = str(self._active_reminder["id"])
                title = self._active_reminder.get("title", "your reminder")
                await self.backend.emit_event(
                    reminder_id,
                    event_type,
                    note=f"Mother said: {message.text}",
                )
                if event_type == "reminder.repeat_requested":
                    desc = self._active_reminder.get("description") or ""
                    yield SpeechChunk(f"Of course Amma... The reminder from {who} is: {title}. {desc}".strip())
                elif event_type == "reminder.acknowledged":
                    self._active_reminder = None
                    yield SpeechChunk(f"Thank you Amma... I will let {who} know that you completed {title}.")
                elif event_type == "reminder.not_completed":
                    yield SpeechChunk(f"That is completely okay Amma... I will gently let {who} know you have not completed {title} yet.")
                elif event_type == "reminder.unable_to_complete":
                    self._active_reminder = None
                    yield SpeechChunk(f"I understand Amma... I will let {who} know that you cannot complete {title}.")
                yield SpeechEnd()
                return

        yield SpeechChunk("I heard you say... " + message.text)
        yield SpeechEnd()


async def main():
    await serve(
        SakhieBrain,
        version="0.2.0",
        cortex_url=os.environ["VOQALIZE_CORTEX_URL"],
        api_key=os.environ["VOQALIZE_AGENT_SECRET"],
    )
