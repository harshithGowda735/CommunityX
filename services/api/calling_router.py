import uuid
from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from db import get_db
from events import hub
from models import (
    Reminder,
    ReminderCallAttempt,
    ReminderEscalationPolicy,
    ReminderEvent,
    User,
)
from security import get_consent_map, get_current_user, record_audit, require_mother_or_authorized_son
from telephony import SimulatedTelephonyProvider, get_telephony_provider, is_within_quiet_hours

router = APIRouter(prefix="/api/v1/calling", tags=["calling"])


def _utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def _policy_out(p: ReminderEscalationPolicy) -> dict[str, Any]:
    return {
        "mother_id": str(p.mother_id),
        "enabled": bool(p.enabled),
        "escalation_delay_minutes": p.escalation_delay_minutes,
        "quiet_hours_start": p.quiet_hours_start,
        "quiet_hours_end": p.quiet_hours_end,
        "max_attempts": p.max_attempts,
        "calling_consent": bool(p.calling_consent),
        "opted_out": bool(p.opted_out),
        "real_provider_configured": False,
        "updated_at": (_utc(p.updated_at) or datetime.now(UTC)).isoformat(),
    }


def _attempt_out(a: ReminderCallAttempt) -> dict[str, Any]:
    return {
        "id": str(a.id),
        "reminder_id": str(a.reminder_id),
        "mother_id": str(a.mother_id),
        "provider": a.provider,
        "provider_call_id": a.provider_call_id,
        "is_simulation": bool(a.is_simulation),
        "status": a.status,
        "attempt_number": a.attempt_number,
        "block_reason": a.block_reason,
        "mother_response": a.mother_response,
        "started_at": _utc(a.started_at).isoformat() if a.started_at else None,
        "ended_at": _utc(a.ended_at).isoformat() if a.ended_at else None,
        "created_at": (_utc(a.created_at) or datetime.now(UTC)).isoformat(),
    }


def _get_or_create_policy(db: Session, mother_id: uuid.UUID) -> ReminderEscalationPolicy:
    policy = db.execute(
        select(ReminderEscalationPolicy).where(ReminderEscalationPolicy.mother_id == mother_id)
    ).scalar_one_or_none()
    if policy is None:
        policy = ReminderEscalationPolicy(mother_id=mother_id)
        db.add(policy)
        db.commit()
        db.refresh(policy)
    return policy


class EscalationPolicyUpdate(BaseModel):
    enabled: bool | None = None
    escalation_delay_minutes: int | None = Field(default=None, ge=5, le=120)
    quiet_hours_start: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    quiet_hours_end: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    max_attempts: int | None = Field(default=None, ge=1, le=5)
    calling_consent: bool | None = None
    opted_out: bool | None = None


class TriggerEscalationRequest(BaseModel):
    reminder_id: uuid.UUID
    idempotency_key: str = Field(..., min_length=4, max_length=128)
    simulate: bool = False


class CallWebhookPayload(BaseModel):
    provider_call_id: str = Field(..., min_length=2, max_length=128)
    status: Literal["ringing", "answered", "no_answer", "busy", "failed", "completed", "cancelled"]
    mother_response: Literal["done", "remind_later", "cannot_now", "unclear"] | None = None


@router.get("/policy")
def get_escalation_policy(
    mother_id: uuid.UUID = Query(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_mother_or_authorized_son(db, user, mother_id)
    return _policy_out(_get_or_create_policy(db, mother_id))


@router.put("/policy")
def update_escalation_policy(
    payload: EscalationPolicyUpdate,
    mother_id: uuid.UUID = Query(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = require_mother_or_authorized_son(db, user, mother_id)
    policy = _get_or_create_policy(db, mother_id)

    # Mother strictly owns calling_consent and opted_out
    if (payload.calling_consent is not None or payload.opted_out is not None) and role != "mother":
        raise HTTPException(
            status_code=403,
            detail="Only the mother may grant/revoke calling consent or opt out of reminder calls.",
        )

    if role == "mother":
        if payload.calling_consent is not None:
            policy.calling_consent = payload.calling_consent
        if payload.opted_out is not None:
            policy.opted_out = payload.opted_out
    else:
        if payload.enabled is not None:
            policy.enabled = payload.enabled
        if payload.escalation_delay_minutes is not None:
            policy.escalation_delay_minutes = payload.escalation_delay_minutes
        if payload.quiet_hours_start is not None:
            policy.quiet_hours_start = payload.quiet_hours_start
        if payload.quiet_hours_end is not None:
            policy.quiet_hours_end = payload.quiet_hours_end
        if payload.max_attempts is not None:
            policy.max_attempts = payload.max_attempts

    policy.updated_by_id = user.id
    policy.updated_at = datetime.now(UTC)
    record_audit(
        db,
        actor_id=user.id,
        action="calling.policy_updated",
        resource_type="reminder_escalation_policy",
        resource_id=str(policy.id),
    )
    db.commit()
    db.refresh(policy)
    return _policy_out(policy)


@router.post("/escalate", status_code=201)
def evaluate_and_trigger_escalation_call(
    payload: TriggerEscalationRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rem = db.get(Reminder, payload.reminder_id)
    if rem is None:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    require_mother_or_authorized_son(db, user, rem.mother_id)

    # Idempotency check
    existing = db.execute(
        select(ReminderCallAttempt).where(ReminderCallAttempt.idempotency_key == payload.idempotency_key)
    ).scalar_one_or_none()
    if existing is not None:
        return _attempt_out(existing)

    mother = db.get(User, rem.mother_id)
    policy = _get_or_create_policy(db, rem.mother_id)
    consent = get_consent_map(db, rem.mother_id)
    now = datetime.now(UTC)

    prior_count = db.execute(
        select(func.count(ReminderCallAttempt.id)).where(
            ReminderCallAttempt.reminder_id == rem.id,
            ReminderCallAttempt.status != "blocked_policy",
        )
    ).scalar_one()

    block_reason: str | None = None
    if rem.status == "acknowledged":
        block_reason = "Reminder is already acknowledged."
    elif policy.opted_out:
        block_reason = "Mother has opted out of reminder calls."
    elif not policy.calling_consent and not consent.get("reminder_call_consent", False):
        block_reason = "Explicit mother calling consent is required."
    elif not policy.enabled:
        block_reason = "Escalation calling policy is disabled."
    elif prior_count >= policy.max_attempts:
        block_reason = f"Retry limit ({policy.max_attempts}) reached."
    elif is_within_quiet_hours(now, mother.timezone if mother else "Asia/Kolkata", policy.quiet_hours_start, policy.quiet_hours_end):
        block_reason = f"Within quiet hours ({policy.quiet_hours_start}-{policy.quiet_hours_end})."

    provider = SimulatedTelephonyProvider() if payload.simulate else get_telephony_provider()
    if block_reason is None and provider is None:
        block_reason = "No approved real telephony provider is configured on the server."

    if block_reason is not None:
        attempt = ReminderCallAttempt(
            reminder_id=rem.id,
            mother_id=rem.mother_id,
            provider="simulated" if payload.simulate else "disabled",
            is_simulation=bool(payload.simulate),
            status="blocked_policy",
            attempt_number=prior_count + 1,
            idempotency_key=payload.idempotency_key,
            block_reason=block_reason,
            created_at=now,
            updated_at=now,
        )
        db.add(attempt)
        record_audit(db, actor_id=user.id, action="calling.attempt_blocked", resource_type="reminder_call_attempt", resource_id=str(rem.id), details={"reason": block_reason})
        db.commit()
        db.refresh(attempt)
        return _attempt_out(attempt)

    call_res = provider.place_reminder_call(
        mother_id=str(rem.mother_id),
        reminder_id=str(rem.id),
        reminder_title=rem.title,
        idempotency_key=payload.idempotency_key,
    )
    attempt = ReminderCallAttempt(
        reminder_id=rem.id,
        mother_id=rem.mother_id,
        provider=call_res["provider"],
        provider_call_id=call_res["provider_call_id"],
        is_simulation=bool(call_res["is_simulation"]),
        status=call_res["status"],
        attempt_number=prior_count + 1,
        idempotency_key=payload.idempotency_key,
        started_at=now,
        created_at=now,
        updated_at=now,
    )
    db.add(attempt)
    record_audit(
        db,
        actor_id=user.id,
        action="calling.attempt_started",
        resource_type="reminder_call_attempt",
        resource_id=str(rem.id),
        details={"provider": attempt.provider, "is_simulation": attempt.is_simulation},
    )
    db.commit()
    db.refresh(attempt)
    hub.publish(str(rem.mother_id), "calling.attempt_updated", {"attempt_id": str(attempt.id), "status": attempt.status, "is_simulation": attempt.is_simulation})
    return _attempt_out(attempt)


@router.post("/webhooks/status")
def receive_call_webhook(
    payload: CallWebhookPayload,
    db: Session = Depends(get_db),
):
    attempt = db.execute(
        select(ReminderCallAttempt).where(ReminderCallAttempt.provider_call_id == payload.provider_call_id)
    ).scalar_one_or_none()
    if attempt is None:
        raise HTTPException(status_code=404, detail="Call attempt not found.")

    # Duplicate/terminal webhook idempotency guard
    if attempt.status == payload.status and attempt.mother_response == payload.mother_response:
        return {"duplicate": True, "attempt": _attempt_out(attempt)}

    now = datetime.now(UTC)
    attempt.status = payload.status
    if payload.mother_response is not None:
        attempt.mother_response = payload.mother_response
    if payload.status in ("completed", "no_answer", "busy", "failed", "cancelled"):
        attempt.ended_at = now
    attempt.updated_at = now

    # Crucial rule: answering a call does NOT acknowledge the reminder.
    # Only explicit mother_response ("done" / "remind_later" / "cannot_now") updates reminder state.
    if payload.mother_response in ("done", "remind_later", "cannot_now"):
        rem = db.get(Reminder, attempt.reminder_id)
        if rem is not None:
            event_map = {
                "done": ("reminder.acknowledged", "acknowledged"),
                "remind_later": ("reminder.repeat_requested", "delivered"),
                "cannot_now": ("reminder.not_completed", "not_completed"),
            }
            ev_type, new_status = event_map[payload.mother_response]
            rem.status = new_status
            if new_status == "acknowledged":
                rem.last_acknowledged_at = now
            rem.updated_at = now
            db.add(
                ReminderEvent(
                    reminder_id=rem.id,
                    mother_id=rem.mother_id,
                    event_type=ev_type,
                    note=f"{'[Simulation] ' if attempt.is_simulation else ''}Recorded from reminder call response: {payload.mother_response}",
                    idempotency_key=f"call:{attempt.id}:{payload.mother_response}",
                )
            )
    db.commit()
    db.refresh(attempt)
    hub.publish(str(attempt.mother_id), "calling.attempt_updated", {"attempt_id": str(attempt.id), "status": attempt.status, "mother_response": attempt.mother_response, "is_simulation": attempt.is_simulation})
    return {"duplicate": False, "attempt": _attempt_out(attempt)}


@router.get("/attempts")
def list_call_attempts(
    mother_id: uuid.UUID = Query(...),
    reminder_id: uuid.UUID | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_mother_or_authorized_son(db, user, mother_id)
    stmt = select(ReminderCallAttempt).where(ReminderCallAttempt.mother_id == mother_id)
    if reminder_id is not None:
        stmt = stmt.where(ReminderCallAttempt.reminder_id == reminder_id)
    rows = db.execute(stmt.order_by(desc(ReminderCallAttempt.created_at)).limit(50)).scalars().all()
    return {"items": [_attempt_out(r) for r in rows]}
