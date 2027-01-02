import uuid
from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, field_validator


ReminderCategory = Literal[
    "food",
    "medication",
    "water",
    "appointments",
    "daily_routine",
    "custom",
]

RecurrenceRule = Literal["none", "daily", "weekdays", "weekly"]

ReminderStatus = Literal[
    "scheduled",
    "delivered",
    "acknowledged",
    "not_completed",
    "missed",
    "paused",
    "cancelled",
]

MealTiming = Literal["before_food", "after_food", "with_food"]

VoiceReminderEventType = Literal[
    "reminder.delivered",
    "reminder.acknowledged",
    "reminder.medicine_taken",
    "reminder.not_completed",
    "reminder.repeat_requested",
    "reminder.unable_to_complete",
]


def validate_timezone(tz: str) -> str:
    try:
        ZoneInfo(tz)
    except Exception as exc:
        raise ValueError(f"Invalid IANA timezone: {tz}") from exc
    return tz


class RegisterRequest(BaseModel):
    display_name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["son", "daughter", "mother"]
    timezone: str = Field(default="Asia/Kolkata", max_length=64)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("A valid email address is required")
        return v.strip().lower()

    @field_validator("timezone")
    @classmethod
    def check_tz(cls, v: str) -> str:
        return validate_timezone(v)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class UserOut(BaseModel):
    id: uuid.UUID
    role: str
    display_name: str
    email: str | None
    timezone: str
    last_active_at: datetime | None
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    user: UserOut


class ProfileUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=100)
    role: Literal["son", "daughter"] | None = None
    timezone: str | None = Field(default=None, max_length=64)

    @field_validator("timezone")
    @classmethod
    def check_tz(cls, v: str | None) -> str | None:
        return validate_timezone(v) if v is not None else None


class PairingCodeCreateRequest(BaseModel):
    mother_display_name: str = Field(default="Amma", min_length=1, max_length=100)


class PairingQrRedeemRequest(BaseModel):
    pairing_code: str = Field(min_length=8, max_length=128)
    mother_display_name: str | None = Field(default=None, max_length=100)


class PairRequest(BaseModel):
    mother_email: str = Field(min_length=3, max_length=255)


class RelationshipOut(BaseModel):
    id: uuid.UUID
    mother_id: uuid.UUID
    family_id: uuid.UUID
    status: str
    consent_revocable: bool
    mother_name: str | None = None
    mother_email: str | None = None
    mother_timezone: str | None = None
    mother_last_active_at: datetime | None = None
    family_name: str | None = None
    accepted_at: datetime | None = None
    created_at: datetime


class ReminderCreate(BaseModel):
    mother_id: uuid.UUID
    title: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    category: ReminderCategory = "custom"
    scheduled_at: datetime
    timezone: str = Field(default="Asia/Kolkata", max_length=64)
    recurrence_rule: RecurrenceRule = "none"
    medicine_name: str | None = Field(default=None, max_length=160)
    prescribed_dosage: str | None = Field(default=None, max_length=120)
    tablet_quantity: str | None = Field(default=None, max_length=80)
    meal_timing: MealTiming | None = None
    prescription_confirmed: bool = False
    prescription_instructions: str | None = Field(default=None, max_length=1000)

    @field_validator("timezone")
    @classmethod
    def check_tz(cls, v: str) -> str:
        return validate_timezone(v)


class ReminderUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    category: ReminderCategory | None = None
    scheduled_at: datetime | None = None
    timezone: str | None = Field(default=None, max_length=64)
    recurrence_rule: RecurrenceRule | None = None
    medicine_name: str | None = Field(default=None, max_length=160)
    prescribed_dosage: str | None = Field(default=None, max_length=120)
    tablet_quantity: str | None = Field(default=None, max_length=80)
    meal_timing: MealTiming | None = None
    prescription_confirmed: bool | None = None
    prescription_instructions: str | None = Field(default=None, max_length=1000)

    @field_validator("timezone")
    @classmethod
    def check_tz(cls, v: str | None) -> str | None:
        return validate_timezone(v) if v is not None else None


class ReminderEventOut(BaseModel):
    id: uuid.UUID
    reminder_id: uuid.UUID
    mother_id: uuid.UUID
    voice_session_id: uuid.UUID | None
    actor_id: uuid.UUID | None
    event_type: str
    note: str | None
    created_at: datetime


class ReminderOut(BaseModel):
    id: uuid.UUID
    mother_id: uuid.UUID
    created_by_id: uuid.UUID
    title: str
    description: str | None
    category: str
    scheduled_at: datetime
    timezone: str
    recurrence_rule: str
    status: str
    next_delivery_at: datetime | None
    delivery_attempts: int
    last_delivered_at: datetime | None
    last_acknowledged_at: datetime | None
    medicine_name: str | None = None
    prescribed_dosage: str | None = None
    tablet_quantity: str | None = None
    meal_timing: str | None = None
    prescription_confirmed: bool = False
    prescription_instructions: str | None = None
    medicine_taken_confirmed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    events: list[ReminderEventOut] = []


class MedicationInstructionOut(BaseModel):
    status: Literal["confirmed", "missing", "conflicting", "ambiguous"]
    safe_to_repeat: bool
    medicine_name: str | None = None
    prescribed_dosage: str | None = None
    tablet_quantity: str | None = None
    meal_timing: str | None = None
    prescription_instructions: str | None = None
    reminder_id: uuid.UUID | None = None
    title: str | None = None
    message: str


class ReminderVoiceEventCreate(BaseModel):
    event_type: VoiceReminderEventType
    voice_session_id: uuid.UUID | None = None
    note: str | None = Field(default=None, max_length=500)
    idempotency_key: str | None = Field(default=None, max_length=128)


class ConsentUpdateRequest(BaseModel):
    conversation_transcript_sharing: bool | None = None
    activity_sharing: bool | None = None
    reminder_status_sharing: bool | None = None
    safety_alert_sharing: bool | None = None
    voice_note_sharing: bool | None = None
    memory_sharing: bool | None = None
    reminder_call_consent: bool | None = None


class ActivityEventOut(BaseModel):
    id: uuid.UUID
    mother_id: uuid.UUID
    voice_session_id: uuid.UUID | None
    event_type: str
    summary: str
    consent_key: str
    created_at: datetime


class ConversationTurnCreate(BaseModel):
    voice_session_id: uuid.UUID | None = None
    speaker: Literal["mother", "sakhie"]
    text: str = Field(min_length=1, max_length=4000)
    language: str = Field(default="en-IN", max_length=32)


class ConversationTurnOut(BaseModel):
    id: uuid.UUID
    voice_session_id: uuid.UUID
    speaker: str
    text: str | None
    language: str
    actions: list[str] = []
    created_at: datetime
    transcript_restricted: bool = False


class ConversationSessionOut(BaseModel):
    id: uuid.UUID
    voqalize_session_id: str
    status: str
    language: str
    created_at: datetime
    ended_at: datetime | None
    summary: str | None
    transcript_sharing_enabled: bool
    turns: list[ConversationTurnOut] = []


class SafetyAlertCreate(BaseModel):
    mother_id: uuid.UUID
    voice_session_id: uuid.UUID | None = None
    alert_type: Literal[
        "scam_warning",
        "otp_social_engineering",
        "emergency_request",
        "family_check_in",
    ]
    severity: Literal["low", "medium", "high", "critical"] = "medium"
    title: str = Field(min_length=1, max_length=160)
    detected_summary: str = Field(min_length=1, max_length=2000)
    action_taken: str = Field(min_length=1, max_length=2000)
    follow_up_needed: bool = True
    is_simulation: bool = False


class SafetyAlertOut(BaseModel):
    id: uuid.UUID
    mother_id: uuid.UUID
    voice_session_id: uuid.UUID | None
    alert_type: str
    severity: str
    title: str
    detected_summary: str
    action_taken: str
    follow_up_needed: bool
    is_simulation: bool
    resolved_at: datetime | None
    created_at: datetime
