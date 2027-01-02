import uuid
from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    role: Mapped[str] = mapped_column(String(16), nullable=False)  # "son" or "mother"
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata", nullable=False)
    last_active_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))


class PairingCode(Base):
    __tablename__ = "pairing_codes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    family_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    code_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    mother_display_name: Mapped[str] = mapped_column(String(100), default="Amma", nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))


class FamilyRelationship(Base):
    __tablename__ = "family_relationships"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mother_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    family_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    consent_revocable: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False)  # pending | accepted | revoked
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    __table_args__ = (
        Index("ix_family_relationship_mother", "mother_id"),
        Index("ix_family_relationship_family", "family_id"),
        UniqueConstraint("mother_id", "family_id", name="uq_family_relationship_pair"),
    )


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class VoiceSession(Base):
    __tablename__ = "voice_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    voqalize_session_id: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    mother_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="created")
    language: Mapped[str] = mapped_column(String(32), default="en-IN", nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    __table_args__ = (Index("ix_voice_sessions_mother", "mother_id"),)


class ConversationMetadata(Base):
    __tablename__ = "conversation_metadata"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    voice_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("voice_sessions.id"), nullable=False)
    consent_authorized: Mapped[bool] = mapped_column(Boolean, default=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)


class ConversationTurn(Base):
    __tablename__ = "conversation_turns"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    voice_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("voice_sessions.id"), nullable=False, index=True)
    mother_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    speaker: Mapped[str] = mapped_column(String(16), nullable=False)  # mother | sakhie
    text: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(32), default="en-IN", nullable=False)
    actions_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True)


class ConsentPreference(Base):
    __tablename__ = "consent_preferences"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    key: Mapped[str] = mapped_column(String(100), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    __table_args__ = (UniqueConstraint("user_id", "key", name="uq_consent_user_key"),)


class Reminder(Base):
    __tablename__ = "reminders"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mother_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    created_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(32), nullable=False, default="custom")
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Kolkata")
    recurrence_rule: Mapped[str] = mapped_column(String(32), nullable=False, default="none")  # none | daily | weekdays | weekly
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="scheduled", index=True)
    next_delivery_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivery_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    medicine_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    prescribed_dosage: Mapped[str | None] = mapped_column(String(120), nullable=True)
    tablet_quantity: Mapped[str | None] = mapped_column(String(80), nullable=True)
    meal_timing: Mapped[str | None] = mapped_column(String(32), nullable=True)  # before_food | after_food | with_food
    prescription_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    prescription_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    medicine_taken_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))


class ReminderEvent(Base):
    __tablename__ = "reminder_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    reminder_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("reminders.id"), nullable=False, index=True)
    mother_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    voice_session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("voice_sessions.id"), nullable=True)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    event_type: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True)


class ActivityEvent(Base):
    __tablename__ = "activity_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mother_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    voice_session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("voice_sessions.id"), nullable=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    summary: Mapped[str] = mapped_column(String(300), nullable=False)
    details_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    consent_key: Mapped[str] = mapped_column(String(64), nullable=False, default="activity_sharing")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True)


class SafetyAlert(Base):
    __tablename__ = "safety_alerts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mother_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    voice_session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("voice_sessions.id"), nullable=True)
    alert_type: Mapped[str] = mapped_column(String(48), nullable=False)  # scam_warning | otp_social_engineering | emergency_request | family_check_in
    severity: Mapped[str] = mapped_column(String(16), nullable=False, default="medium")  # low | medium | high | critical
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    detected_summary: Mapped[str] = mapped_column(Text, nullable=False)
    action_taken: Mapped[str] = mapped_column(Text, nullable=False)
    follow_up_needed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_simulation: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_app: Mapped[str | None] = mapped_column(String(80), nullable=True)
    evidence_provenance: Mapped[str] = mapped_column(String(48), default="notification_text", nullable=False)
    risk_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    indicators_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommended_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    detection_confidence: Mapped[str] = mapped_column(String(24), default="medium", nullable=False)
    follow_up_questions_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    follow_up_answers_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    incident_status: Mapped[str] = mapped_column(String(32), default="open", nullable=False, index=True)
    warning_acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    redacted_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True)


class Memory(Base):
    __tablename__ = "memories"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mother_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_key: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending", index=True)
    # status: pending | confirmed | superseded | archived | deleted
    confidence: Mapped[str] = mapped_column(String(32), nullable=False, default="needs_confirmation")
    # confidence: confirmed | needs_confirmation | uncertain
    shared_with_family: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    source_session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("voice_sessions.id"), nullable=True)
    source_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    supersedes_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("memories.id"), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    last_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))


class MemoryEvent(Base):
    __tablename__ = "memory_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    memory_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("memories.id"), nullable=False, index=True)
    mother_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    event_type: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    previous_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True)


class ActionExecution(Base):
    __tablename__ = "action_executions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mother_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    requested_by_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    voice_session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("voice_sessions.id"), nullable=True)
    action_type: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    arguments_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    authorization_result: Mapped[str] = mapped_column(String(32), nullable=False, default="authorized")
    confirmation_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="proposed", index=True)
    result_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    audit_event_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("audit_events.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))


class TravelRequest(Base):
    __tablename__ = "travel_requests"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mother_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    voice_session_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("voice_sessions.id"), nullable=True)
    state: Mapped[str] = mapped_column(String(32), nullable=False, default="DESTINATION_REQUIRED", index=True)
    # IDLE | DESTINATION_REQUIRED | LOCATION_RESOLUTION | FARE_ESTIMATE | AWAITING_CONFIRMATION | BOOKING | BOOKED | FAILED | CANCELLED
    destination_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    destination_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    destination_lat: Mapped[str | None] = mapped_column(String(32), nullable=True)
    destination_lng: Mapped[str | None] = mapped_column(String(32), nullable=True)
    pickup_label: Mapped[str | None] = mapped_column(Text, nullable=True)
    pickup_lat: Mapped[str | None] = mapped_column(String(32), nullable=True)
    pickup_lng: Mapped[str | None] = mapped_column(String(32), nullable=True)
    vehicle_category: Mapped[str] = mapped_column(String(64), nullable=False, default="Uber Auto")
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="INR")
    fare_estimate_text: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reported_fare_amount: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fare_reported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    estimate_source: Mapped[str] = mapped_column(String(48), nullable=False, default="unavailable")  # uber_api | user_reported | deep_link_only | unavailable
    provider: Mapped[str] = mapped_column(String(32), nullable=False, default="uber")
    handoff_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    estimate_retrieved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    estimate_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    uber_deep_link: Mapped[str | None] = mapped_column(Text, nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    user_reported_outcome: Mapped[str | None] = mapped_column(String(48), nullable=True)  # user_reported_booked | user_reported_cancelled
    outcome_reported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    booking_verified_by_provider: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    booking_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))


class ReminderEscalationPolicy(Base):
    __tablename__ = "reminder_escalation_policies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mother_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, unique=True, index=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    escalation_delay_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    quiet_hours_start: Mapped[str] = mapped_column(String(5), nullable=False, default="21:30")
    quiet_hours_end: Mapped[str] = mapped_column(String(5), nullable=False, default="07:30")
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    calling_consent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    opted_out: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    updated_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))


class ReminderCallAttempt(Base):
    __tablename__ = "reminder_call_attempts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    reminder_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("reminders.id"), nullable=False, index=True)
    mother_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(48), nullable=False, default="simulated")
    provider_call_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    is_simulation: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="scheduled", index=True)
    # scheduled | dialing | ringing | answered | no_answer | busy | failed | completed | cancelled | blocked_policy
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    block_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    mother_response: Mapped[str | None] = mapped_column(String(48), nullable=True)
    # done | remind_later | cannot_now | unclear
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_id: Mapped[str] = mapped_column(String(128), nullable=False)
    details_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))
