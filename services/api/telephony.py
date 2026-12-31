import os
import uuid
from abc import ABC, abstractmethod
from datetime import UTC, datetime, time
from typing import Any
from zoneinfo import ZoneInfo


def is_within_quiet_hours(
    now_utc: datetime,
    timezone_name: str,
    quiet_start: str,
    quiet_end: str,
) -> bool:
    """Return True if local time falls within [quiet_start, quiet_end)."""
    try:
        tz = ZoneInfo(timezone_name or "Asia/Kolkata")
    except Exception:
        tz = ZoneInfo("Asia/Kolkata")
    local_t = now_utc.astimezone(tz).time().replace(second=0, microsecond=0)
    try:
        sh, sm = (int(x) for x in quiet_start.split(":"))
        eh, em = (int(x) for x in quiet_end.split(":"))
        start_t = time(sh, sm)
        end_t = time(eh, em)
    except Exception:
        return False
    if start_t <= end_t:
        return start_t <= local_t < end_t
    # Overnight window (e.g. 21:30 -> 07:30)
    return local_t >= start_t or local_t < end_t


class TelephonyProvider(ABC):
    """Provider-independent outbound reminder calling interface.

    Voqalize currently handles in-app WebRTC voice sessions and does not directly
    dial Indian PSTN numbers. Real providers (e.g. Exotel, Knowlarity, Plivo,
    Twilio) require approved accounts, Indian DLT/consent compliance, server-side
    credentials, and webhook verification.
    """

    name: str
    is_simulation: bool

    @abstractmethod
    def place_reminder_call(
        self,
        *,
        mother_id: str,
        reminder_id: str,
        reminder_title: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        """Initiate an outbound reminder call (never impersonates family)."""


class SimulatedTelephonyProvider(TelephonyProvider):
    """Clearly labeled simulated provider for automated tests and dry runs.

    Never places a real phone call and never claims production PSTN delivery.
    """

    name = "simulated"
    is_simulation = True

    def place_reminder_call(
        self,
        *,
        mother_id: str,
        reminder_id: str,
        reminder_title: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        return {
            "provider": self.name,
            "is_simulation": True,
            "provider_call_id": f"sim-{uuid.uuid4().hex[:12]}",
            "status": "dialing",
            "spoken_script": (
                f"Sakhie calling, Maa. It is time for your {reminder_title} reminder. "
                "Have you completed it?"
            ),
        }


def get_telephony_provider() -> TelephonyProvider | None:
    """Return configured telephony provider.

    Real PSTN providers are intentionally disabled unless explicitly configured
    with credentials and compliance approval.
    """
    mode = os.environ.get("SAKHIE_TELEPHONY_PROVIDER", "disabled").strip().lower()
    if mode == "simulated":
        return SimulatedTelephonyProvider()
    # Future real providers (exotel / plivo / twilio) plug in here when approved.
    return None
