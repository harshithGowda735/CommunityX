import asyncio
import json
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from db import get_db
from events import hub
from models import (
    ActivityEvent,
    AuditEvent,
    AuthSession,
    ConsentPreference,
    ConversationMetadata,
    ConversationTurn,
    FamilyRelationship,
    PairingCode,
    Reminder,
    ReminderEvent,
    SafetyAlert,
    User,
    VoiceSession,
)
from schemas import (
    ActivityEventOut,
    AuthResponse,
    ConsentUpdateRequest,
    ConversationSessionOut,
    ConversationTurnCreate,
    ConversationTurnOut,
    LoginRequest,
    MedicationInstructionOut,
    PairingCodeCreateRequest,
    PairingQrRedeemRequest,
    PairRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    RelationshipOut,
    ReminderCreate,
    ReminderEventOut,
    ReminderOut,
    ReminderUpdate,
    ReminderVoiceEventCreate,
    SafetyAlertCreate,
    SafetyAlertOut,
    UserOut,
)
from security import (
    CAREGIVER_ROLES,
    CONSENT_KEYS,
    _extract_bearer_token,
    create_auth_session,
    emit_activity,
    ensure_default_consents,
    get_consent_map,
    get_current_user,
    hash_password,
    hash_token,
    record_audit,
    require_mother_or_authorized_son,
    require_son_for_mother,
    verify_password,
)

router = APIRouter(prefix="/api/v1")


def _utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        role=user.role,
        display_name=user.display_name,
        email=user.email,
        timezone=user.timezone,
        last_active_at=_utc(user.last_active_at),
        created_at=_utc(user.created_at) or datetime.now(UTC),
    )


def _reminder_out(db: Session, reminder: Reminder, include_events: bool = True) -> ReminderOut:
    events: list[ReminderEventOut] = []
    if include_events:
        rows = db.execute(
            select(ReminderEvent)
            .where(ReminderEvent.reminder_id == reminder.id)
            .order_by(desc(ReminderEvent.created_at))
        ).scalars().all()
        events = [
            ReminderEventOut(
                id=e.id,
                reminder_id=e.reminder_id,
                mother_id=e.mother_id,
                voice_session_id=e.voice_session_id,
                actor_id=e.actor_id,
                event_type=e.event_type,
                note=e.note,
                created_at=_utc(e.created_at) or datetime.now(UTC),
            )
            for e in rows
        ]
    return ReminderOut(
        id=reminder.id,
        mother_id=reminder.mother_id,
        created_by_id=reminder.created_by_id,
        title=reminder.title,
        description=reminder.description,
        category=reminder.category,
        scheduled_at=_utc(reminder.scheduled_at) or datetime.now(UTC),
        timezone=reminder.timezone,
        recurrence_rule=reminder.recurrence_rule,
        status=reminder.status,
        next_delivery_at=_utc(reminder.next_delivery_at),
        delivery_attempts=reminder.delivery_attempts,
        last_delivered_at=_utc(reminder.last_delivered_at),
        last_acknowledged_at=_utc(reminder.last_acknowledged_at),
        medicine_name=reminder.medicine_name,
        prescribed_dosage=reminder.prescribed_dosage,
        tablet_quantity=reminder.tablet_quantity,
        meal_timing=reminder.meal_timing,
        prescription_confirmed=bool(reminder.prescription_confirmed),
        prescription_instructions=reminder.prescription_instructions,
        medicine_taken_confirmed_at=_utc(reminder.medicine_taken_confirmed_at),
        created_at=_utc(reminder.created_at) or datetime.now(UTC),
        updated_at=_utc(reminder.updated_at) or datetime.now(UTC),
        events=events,
    )


def _clean_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _evaluate_medication_instructions(
    reminders: list[Reminder],
    query: str | None = None,
) -> MedicationInstructionOut:
    """Return confirmed dosage/tablet instructions ONLY when unambiguous and non-conflicting.

    Never invents dosages, tablet counts, or meal timing.
    """
    active = [
        r
        for r in reminders
        if r.category == "medication" and r.status not in ("cancelled", "paused")
    ]
    if not active:
        return MedicationInstructionOut(
            status="missing",
            safe_to_repeat=False,
            message="No confirmed medication instructions are recorded here.",
        )

    q = (query or "").strip().lower()
    # Ignore generic filler words so queries like "how many tablets should I take" still inspect active meds.
    generic_tokens = {
        "how", "many", "tablet", "tablets", "pill", "pills", "medicine", "medication",
        "dosage", "dose", "much", "should", "take", "my", "the", "what", "is", "for",
        "before", "after", "food", "meal", "eat", "with", "morning", "evening", "night",
        "please", "tell", "me", "maga", "beta", "amma", "maa",
    }
    search_tokens = [tok for tok in q.replace("?", " ").replace(",", " ").split() if len(tok) >= 3 and tok not in generic_tokens]

    candidates = active
    if search_tokens:
        matched = [
            r for r in active
            if any(
                tok in f"{r.medicine_name or ''} {r.title or ''}".lower()
                for tok in search_tokens
            )
        ]
        if matched:
            candidates = matched

    # Group candidates by normalized medicine label to distinguish conflicts vs multiple distinct medicines.
    def _med_key(r: Reminder) -> str:
        return (r.medicine_name or r.title or "").strip().lower()

    confirmed = [
        r for r in candidates
        if r.prescription_confirmed and (r.prescribed_dosage or r.tablet_quantity)
    ]

    # Check conflicts across ANY active matching records sharing the same medicine name.
    by_name: dict[str, list[Reminder]] = {}
    for r in candidates:
        by_name.setdefault(_med_key(r), []).append(r)

    for key, group in by_name.items():
        if len(group) > 1:
            dosages = {(g.prescribed_dosage or "").strip().lower() for g in group if (g.prescribed_dosage or "").strip()}
            quantities = {(g.tablet_quantity or "").strip().lower() for g in group if (g.tablet_quantity or "").strip()}
            timings = {(g.meal_timing or "").strip().lower() for g in group if (g.meal_timing or "").strip()}
            if len(dosages) > 1 or len(quantities) > 1 or len(timings) > 1:
                return MedicationInstructionOut(
                    status="conflicting",
                    safe_to_repeat=False,
                    medicine_name=group[0].medicine_name or group[0].title,
                    message="Conflicting medication instructions were found. Please check your prescription or ask your doctor or pharmacist.",
                )

    if not confirmed:
        return MedicationInstructionOut(
            status="missing",
            safe_to_repeat=False,
            message="No confirmed dosage or tablet instructions are recorded here.",
        )

    confirmed_names = {_med_key(r) for r in confirmed}
    if len(confirmed_names) > 1:
        return MedicationInstructionOut(
            status="ambiguous",
            safe_to_repeat=False,
            message="Multiple medicines are scheduled. Please say which medicine you are asking about.",
        )

    # All confirmed candidates belong to the same medicine and do not conflict.
    chosen = confirmed[0]
    parts: list[str] = []
    label = chosen.medicine_name or chosen.title
    parts.append(f"Recorded instructions for {label}:")
    if chosen.tablet_quantity:
        parts.append(chosen.tablet_quantity)
    if chosen.prescribed_dosage:
        parts.append(chosen.prescribed_dosage)
    if chosen.meal_timing == "before_food":
        parts.append("take before food")
    elif chosen.meal_timing == "after_food":
        parts.append("take after food")
    elif chosen.meal_timing == "with_food":
        parts.append("take with food")
    if chosen.prescription_instructions:
        parts.append(chosen.prescription_instructions)

    return MedicationInstructionOut(
        status="confirmed",
        safe_to_repeat=True,
        medicine_name=chosen.medicine_name or chosen.title,
        prescribed_dosage=chosen.prescribed_dosage,
        tablet_quantity=chosen.tablet_quantity,
        meal_timing=chosen.meal_timing,
        prescription_instructions=chosen.prescription_instructions,
        reminder_id=chosen.id,
        title=chosen.title,
        message=" ".join(parts),
    )


def _next_occurrence(current: datetime, rule: str) -> datetime | None:
    if rule == "daily":
        return current + timedelta(days=1)
    if rule == "weekly":
        return current + timedelta(days=7)
    if rule == "weekdays":
        nxt = current + timedelta(days=1)
        while nxt.weekday() >= 5:
            nxt += timedelta(days=1)
        return nxt
    return None


def _relationship_out(db: Session, rel: FamilyRelationship) -> RelationshipOut:
    mother = db.get(User, rel.mother_id)
    family = db.get(User, rel.family_id)
    return RelationshipOut(
        id=rel.id,
        mother_id=rel.mother_id,
        family_id=rel.family_id,
        status=rel.status,
        consent_revocable=rel.consent_revocable,
        mother_name=mother.display_name if mother else None,
        mother_email=mother.email if mother else None,
        mother_timezone=mother.timezone if mother else None,
        mother_last_active_at=_utc(mother.last_active_at) if mother else None,
        family_name=family.display_name if family else None,
        accepted_at=_utc(rel.accepted_at),
        created_at=_utc(rel.created_at) or datetime.now(UTC),
    )


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------

@router.post("/auth/register", response_model=AuthResponse, status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = User(
        role=payload.role,
        display_name=payload.display_name.strip(),
        email=payload.email,
        password_hash=hash_password(payload.password),
        timezone=payload.timezone,
        last_active_at=datetime.now(UTC),
        created_at=datetime.now(UTC),
    )
    db.add(user)
    db.flush()
    if user.role == "mother":
        ensure_default_consents(db, user.id)
    record_audit(
        db,
        actor_id=user.id,
        action="auth.registered",
        resource_type="user",
        resource_id=str(user.id),
        details={"role": user.role},
    )
    token, expires_at = create_auth_session(db, user)
    return AuthResponse(access_token=token, expires_at=expires_at, user=_user_out(user))


@router.post("/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    record_audit(
        db,
        actor_id=user.id,
        action="auth.logged_in",
        resource_type="user",
        resource_id=str(user.id),
    )
    token, expires_at = create_auth_session(db, user)
    return AuthResponse(access_token=token, expires_at=expires_at, user=_user_out(user))


@router.post("/auth/demo-login", response_model=AuthResponse)
def demo_login(db: Session = Depends(get_db)):
    """Opt-in env-gated judge demo login (off by default unless enabled in server .env).

    Never hardcodes passwords or emails in frontend code or git history.
    """
    import os

    enabled = os.environ.get("SAKHIE_ENABLE_DEMO_LOGIN", "false").strip().lower() == "true"
    demo_email = os.environ.get("SAKHIE_DEMO_USER_EMAIL", "").strip().lower()
    if not enabled or not demo_email:
        raise HTTPException(
            status_code=403,
            detail="Judge demo login is not enabled on this server.",
        )
    user = db.execute(select(User).where(User.email == demo_email)).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="Configured demo account was not found.")
    record_audit(
        db,
        actor_id=user.id,
        action="auth.demo_login",
        resource_type="user",
        resource_id=str(user.id),
    )
    token, expires_at = create_auth_session(db, user)
    return AuthResponse(access_token=token, expires_at=expires_at, user=_user_out(user))


@router.post("/auth/logout")
def logout(
    raw_token: str = Depends(_extract_bearer_token),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = db.execute(
        select(AuthSession).where(AuthSession.token_hash == hash_token(raw_token))
    ).scalar_one_or_none()
    if sess is not None:
        sess.revoked_at = datetime.now(UTC)
    record_audit(
        db,
        actor_id=user.id,
        action="auth.logged_out",
        resource_type="auth_session",
        resource_id=str(sess.id) if sess else "unknown",
    )
    db.commit()
    return {"status": "logged_out"}


@router.get("/auth/me", response_model=UserOut)
def auth_me(user: User = Depends(get_current_user)):
    return _user_out(user)


@router.patch("/auth/me", response_model=UserOut)
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.display_name is not None:
        user.display_name = payload.display_name.strip()
    if payload.role is not None:
        if user.role not in CAREGIVER_ROLES:
            raise HTTPException(status_code=403, detail="Only son or daughter accounts can update relationship role.")
        user.role = payload.role
    if payload.timezone is not None:
        user.timezone = payload.timezone
    record_audit(
        db,
        actor_id=user.id,
        action="profile.updated",
        resource_type="user",
        resource_id=str(user.id),
        details={"display_name": user.display_name, "role": user.role},
    )
    db.commit()
    db.refresh(user)
    # Notify any paired mother dashboards
    rels = db.execute(
        select(FamilyRelationship).where(FamilyRelationship.family_id == user.id)
    ).scalars().all()
    for rel in rels:
        hub.publish(
            str(rel.mother_id),
            "caregiver.updated",
            {"display_name": user.display_name, "role": user.role},
        )
    return _user_out(user)


# ---------------------------------------------------------------------------
# Family relationships & pairing
# ---------------------------------------------------------------------------

@router.get("/families", response_model=list[RelationshipOut])
def list_families(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role in CAREGIVER_ROLES:
        rows = db.execute(
            select(FamilyRelationship).where(FamilyRelationship.family_id == user.id)
        ).scalars().all()
    else:
        rows = db.execute(
            select(FamilyRelationship).where(FamilyRelationship.mother_id == user.id)
        ).scalars().all()
    return [_relationship_out(db, r) for r in rows]


@router.post("/families/pairing-code", status_code=201)
def create_pairing_code(
    payload: PairingCodeCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role not in CAREGIVER_ROLES:
        raise HTTPException(status_code=403, detail="Only a son or daughter account may generate a pairing QR code.")
    raw_code = f"SP-{secrets.token_urlsafe(12)}"
    expires_at = datetime.now(UTC) + timedelta(minutes=15)
    entry = PairingCode(
        family_id=user.id,
        code_hash=hash_token(raw_code),
        mother_display_name=payload.mother_display_name.strip() or "Amma",
        expires_at=expires_at,
        created_at=datetime.now(UTC),
    )
    db.add(entry)
    record_audit(
        db,
        actor_id=user.id,
        action="family.pairing_code_created",
        resource_type="pairing_code",
        resource_id=str(entry.id),
    )
    db.commit()
    return {
        "pairing_code": raw_code,
        "mother_display_name": entry.mother_display_name,
        "caregiver_name": user.display_name,
        "caregiver_role": user.role,
        "expires_at": expires_at.isoformat(),
    }


@router.post("/families/pair-by-qr", status_code=201)
def pair_by_qr(payload: PairingQrRedeemRequest, db: Session = Depends(get_db)):
    code_hash = hash_token(payload.pairing_code.strip())
    entry = db.execute(
        select(PairingCode).where(PairingCode.code_hash == code_hash)
    ).scalar_one_or_none()
    if entry is None or entry.used_at is not None:
        raise HTTPException(status_code=400, detail="Invalid or already-used QR pairing code.")
    expires_at = _utc(entry.expires_at) or datetime.now(UTC)
    if expires_at <= datetime.now(UTC):
        raise HTTPException(status_code=400, detail="QR pairing code has expired. Please generate a new one.")

    caregiver = db.get(User, entry.family_id)
    if caregiver is None:
        raise HTTPException(status_code=404, detail="Family account not found.")

    mother_name = (payload.mother_display_name or entry.mother_display_name or "Amma").strip()
    mother = User(
        role="mother",
        display_name=mother_name,
        email=None,
        password_hash=None,
        timezone=caregiver.timezone or "Asia/Kolkata",
        last_active_at=datetime.now(UTC),
        created_at=datetime.now(UTC),
    )
    db.add(mother)
    db.flush()
    ensure_default_consents(db, mother.id)

    rel = FamilyRelationship(
        mother_id=mother.id,
        family_id=caregiver.id,
        status="accepted",
        consent_revocable=True,
        accepted_at=datetime.now(UTC),
        created_at=datetime.now(UTC),
    )
    db.add(rel)
    entry.used_at = datetime.now(UTC)
    emit_activity(
        db,
        mother_id=mother.id,
        event_type="family.pairing_accepted",
        summary=f"{mother.display_name}'s phone paired with {caregiver.display_name} via QR code.",
        consent_key="activity_sharing",
    )
    record_audit(
        db,
        actor_id=mother.id,
        action="family.paired_by_qr",
        resource_type="family_relationship",
        resource_id=str(rel.id),
        details={"caregiver_id": str(caregiver.id), "caregiver_name": caregiver.display_name},
    )
    token, token_expires = create_auth_session(db, mother)
    hub.publish(
        str(mother.id),
        "family.pairing_accepted",
        {"relationship_id": str(rel.id), "caregiver_name": caregiver.display_name},
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_at": token_expires.isoformat(),
        "mother": _user_out(mother).model_dump(mode="json"),
        "caregiver": {
            "id": str(caregiver.id),
            "display_name": caregiver.display_name,
            "role": caregiver.role,
        },
        "relationship_id": str(rel.id),
    }


@router.get("/mothers/{mother_id}/caregiver")
def get_primary_caregiver(
    mother_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_mother_or_authorized_son(db, user, mother_id)
    rel = db.execute(
        select(FamilyRelationship)
        .where(
            FamilyRelationship.mother_id == mother_id,
            FamilyRelationship.status == "accepted",
        )
        .order_by(desc(FamilyRelationship.accepted_at))
        .limit(1)
    ).scalar_one_or_none()
    if rel is None:
        return {"caregiver": None}
    caregiver = db.get(User, rel.family_id)
    if caregiver is None:
        return {"caregiver": None}
    return {
        "caregiver": {
            "id": str(caregiver.id),
            "display_name": caregiver.display_name,
            "role": caregiver.role,
        }
    }


@router.post("/families/request", response_model=RelationshipOut, status_code=201)
def request_pairing(
    payload: PairRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role not in CAREGIVER_ROLES:
        raise HTTPException(status_code=403, detail="Only a son or daughter account may request pairing.")
    mother = db.execute(
        select(User).where(User.email == payload.mother_email.strip().lower(), User.role == "mother")
    ).scalar_one_or_none()
    if mother is None:
        raise HTTPException(status_code=404, detail="Mother account not found.")
    existing = db.execute(
        select(FamilyRelationship).where(
            FamilyRelationship.mother_id == mother.id,
            FamilyRelationship.family_id == user.id,
        )
    ).scalar_one_or_none()
    if existing is not None:
        if existing.status == "revoked":
            existing.status = "pending"
            existing.accepted_at = None
            db.commit()
            db.refresh(existing)
        return _relationship_out(db, existing)
    rel = FamilyRelationship(
        mother_id=mother.id,
        family_id=user.id,
        status="pending",
        consent_revocable=True,
        created_at=datetime.now(UTC),
    )
    db.add(rel)
    db.flush()
    record_audit(
        db,
        actor_id=user.id,
        action="family.pairing_requested",
        resource_type="family_relationship",
        resource_id=str(rel.id),
        details={"mother_id": str(mother.id)},
    )
    db.commit()
    db.refresh(rel)
    hub.publish(str(mother.id), "family.pairing_requested", {"relationship_id": str(rel.id)})
    return _relationship_out(db, rel)


@router.post("/families/{relationship_id}/accept", response_model=RelationshipOut)
def accept_pairing(
    relationship_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rel = db.get(FamilyRelationship, relationship_id)
    if rel is None:
        raise HTTPException(status_code=404, detail="Pairing request not found.")
    if user.role != "mother" or rel.mother_id != user.id:
        raise HTTPException(status_code=403, detail="Only the mother account may accept pairing.")
    rel.status = "accepted"
    rel.accepted_at = datetime.now(UTC)
    ensure_default_consents(db, user.id)
    record_audit(
        db,
        actor_id=user.id,
        action="family.pairing_accepted",
        resource_type="family_relationship",
        resource_id=str(rel.id),
    )
    emit_activity(
        db,
        mother_id=user.id,
        event_type="family.pairing_accepted",
        summary="Mother accepted family dashboard pairing.",
        consent_key="activity_sharing",
    )
    db.commit()
    db.refresh(rel)
    hub.publish(str(user.id), "family.pairing_accepted", {"relationship_id": str(rel.id)})
    return _relationship_out(db, rel)


@router.post("/families/{relationship_id}/revoke", response_model=RelationshipOut)
def revoke_pairing(
    relationship_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rel = db.get(FamilyRelationship, relationship_id)
    if rel is None:
        raise HTTPException(status_code=404, detail="Pairing request not found.")
    if not ((user.role == "mother" and rel.mother_id == user.id) or (user.role in CAREGIVER_ROLES and rel.family_id == user.id)):
        raise HTTPException(status_code=403, detail="Only the paired mother or caregiver may remove this pairing.")
    rel.status = "revoked"
    record_audit(
        db,
        actor_id=user.id,
        action="family.pairing_revoked",
        resource_type="family_relationship",
        resource_id=str(rel.id),
    )
    db.commit()
    db.refresh(rel)
    hub.publish(str(rel.mother_id), "family.pairing_revoked", {"relationship_id": str(rel.id)})
    return _relationship_out(db, rel)


# ---------------------------------------------------------------------------
# Consent & preferences (mother owns privacy; son is read-only)
# ---------------------------------------------------------------------------

@router.get("/mothers/{mother_id}/consent")
def read_consent(
    mother_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_mother_or_authorized_son(db, user, mother_id)
    mother = db.get(User, mother_id)
    return {
        "mother_id": str(mother_id),
        "timezone": mother.timezone if mother else "Asia/Kolkata",
        "can_edit": user.role == "mother" and user.id == mother_id,
        "permissions": get_consent_map(db, mother_id),
    }


@router.put("/mothers/{mother_id}/consent")
def update_consent(
    mother_id: uuid.UUID,
    payload: ConsentUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role != "mother" or user.id != mother_id:
        raise HTTPException(
            status_code=403,
            detail="Only the mother may update her privacy and consent settings.",
        )
    ensure_default_consents(db, mother_id)
    changes: dict[str, bool] = {}
    for key in CONSENT_KEYS:
        val = getattr(payload, key)
        if val is not None:
            row = db.execute(
                select(ConsentPreference).where(
                    ConsentPreference.user_id == mother_id,
                    ConsentPreference.key == key,
                )
            ).scalar_one()
            row.enabled = val
            row.updated_at = datetime.now(UTC)
            changes[key] = val
    if changes:
        record_audit(
            db,
            actor_id=user.id,
            action="consent.updated",
            resource_type="consent_preferences",
            resource_id=str(mother_id),
            details=changes,
        )
        db.commit()
        hub.publish(str(mother_id), "consent.updated", {"changes": changes})
    return {
        "mother_id": str(mother_id),
        "can_edit": True,
        "permissions": get_consent_map(db, mother_id),
    }


# ---------------------------------------------------------------------------
# Reminders — SON-CONTROLLED CRUD; MOTHER CANNOT CREATE/EDIT/PAUSE/CANCEL
# ---------------------------------------------------------------------------

@router.get("/reminders", response_model=list[ReminderOut])
def list_reminders(
    mother_id: uuid.UUID,
    status: str | None = Query(default=None),
    category: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = require_mother_or_authorized_son(db, user, mother_id)
    if role == "son":
        consent = get_consent_map(db, mother_id)
        if not consent.get("reminder_status_sharing", True):
            raise HTTPException(
                status_code=403,
                detail="Mother has disabled reminder status sharing.",
            )
    stmt = select(Reminder).where(Reminder.mother_id == mother_id)
    if status:
        stmt = stmt.where(Reminder.status == status)
    if category:
        stmt = stmt.where(Reminder.category == category)
    rows = db.execute(stmt.order_by(Reminder.scheduled_at.asc())).scalars().all()
    return [_reminder_out(db, r, include_events=True) for r in rows]


@router.get("/reminders/medication-instructions", response_model=MedicationInstructionOut)
def get_medication_instructions(
    mother_id: uuid.UUID,
    query: str | None = Query(default=None, max_length=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = require_mother_or_authorized_son(db, user, mother_id)
    if role == "son":
        consent = get_consent_map(db, mother_id)
        if not consent.get("reminder_status_sharing", True):
            raise HTTPException(
                status_code=403,
                detail="Mother has disabled reminder status sharing.",
            )
    rows = db.execute(
        select(Reminder)
        .where(
            Reminder.mother_id == mother_id,
            Reminder.category == "medication",
            Reminder.status.not_in(("cancelled", "paused")),
        )
        .order_by(Reminder.scheduled_at.asc())
    ).scalars().all()
    return _evaluate_medication_instructions(rows, query=query)


@router.get("/reminders/due", response_model=list[ReminderOut])
def list_due_reminders(
    mother_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_mother_or_authorized_son(db, user, mother_id)
    now = datetime.now(UTC)
    rows = db.execute(
        select(Reminder).where(
            Reminder.mother_id == mother_id,
            Reminder.status.in_(("scheduled", "delivered", "not_completed")),
            Reminder.scheduled_at <= now,
        ).order_by(Reminder.scheduled_at.asc())
    ).scalars().all()
    return [_reminder_out(db, r, include_events=False) for r in rows]


@router.post("/reminders", response_model=ReminderOut, status_code=201)
def create_reminder(
    payload: ReminderCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_son_for_mother(db, user, payload.mother_id)
    scheduled_utc = _utc(payload.scheduled_at) or datetime.now(UTC)
    now = datetime.now(UTC)
    reminder = Reminder(
        mother_id=payload.mother_id,
        created_by_id=user.id,
        title=payload.title.strip(),
        description=payload.description.strip() if payload.description else None,
        category=payload.category,
        scheduled_at=scheduled_utc,
        timezone=payload.timezone,
        recurrence_rule=payload.recurrence_rule,
        status="scheduled",
        next_delivery_at=scheduled_utc,
        medicine_name=_clean_optional_text(payload.medicine_name),
        prescribed_dosage=_clean_optional_text(payload.prescribed_dosage),
        tablet_quantity=_clean_optional_text(payload.tablet_quantity),
        meal_timing=payload.meal_timing,
        prescription_confirmed=bool(payload.prescription_confirmed),
        prescription_instructions=_clean_optional_text(payload.prescription_instructions),
        created_at=now,
        updated_at=now,
    )
    db.add(reminder)
    db.flush()
    db.add(
        ReminderEvent(
            reminder_id=reminder.id,
            mother_id=payload.mother_id,
            actor_id=user.id,
            event_type="reminder.created",
            note=f"Scheduled by {user.display_name}",
            created_at=now,
        )
    )
    record_audit(
        db,
        actor_id=user.id,
        action="reminder.created",
        resource_type="reminder",
        resource_id=str(reminder.id),
        details={"mother_id": str(payload.mother_id), "category": payload.category},
    )
    db.commit()
    db.refresh(reminder)
    hub.publish(str(payload.mother_id), "reminder.created", {"reminder_id": str(reminder.id)})
    return _reminder_out(db, reminder)


@router.get("/reminders/{reminder_id}", response_model=ReminderOut)
def get_reminder(
    reminder_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    reminder = db.get(Reminder, reminder_id)
    if reminder is None:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    role = require_mother_or_authorized_son(db, user, reminder.mother_id)
    if role == "son" and not get_consent_map(db, reminder.mother_id).get("reminder_status_sharing", True):
        raise HTTPException(status_code=403, detail="Mother has disabled reminder status sharing.")
    return _reminder_out(db, reminder)


@router.patch("/reminders/{reminder_id}", response_model=ReminderOut)
def update_reminder(
    reminder_id: uuid.UUID,
    payload: ReminderUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    reminder = db.get(Reminder, reminder_id)
    if reminder is None:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    require_son_for_mother(db, user, reminder.mother_id)
    if payload.title is not None:
        reminder.title = payload.title.strip()
    if payload.description is not None:
        reminder.description = payload.description.strip() or None
    if payload.category is not None:
        reminder.category = payload.category
    if payload.scheduled_at is not None:
        reminder.scheduled_at = _utc(payload.scheduled_at) or reminder.scheduled_at
        if reminder.status == "scheduled":
            reminder.next_delivery_at = reminder.scheduled_at
    if payload.timezone is not None:
        reminder.timezone = payload.timezone
    if payload.recurrence_rule is not None:
        reminder.recurrence_rule = payload.recurrence_rule
    if "medicine_name" in payload.model_fields_set:
        reminder.medicine_name = _clean_optional_text(payload.medicine_name)
    if "prescribed_dosage" in payload.model_fields_set:
        reminder.prescribed_dosage = _clean_optional_text(payload.prescribed_dosage)
    if "tablet_quantity" in payload.model_fields_set:
        reminder.tablet_quantity = _clean_optional_text(payload.tablet_quantity)
    if "meal_timing" in payload.model_fields_set:
        reminder.meal_timing = payload.meal_timing
    if payload.prescription_confirmed is not None:
        reminder.prescription_confirmed = bool(payload.prescription_confirmed)
    if "prescription_instructions" in payload.model_fields_set:
        reminder.prescription_instructions = _clean_optional_text(payload.prescription_instructions)
    reminder.updated_at = datetime.now(UTC)
    db.add(
        ReminderEvent(
            reminder_id=reminder.id,
            mother_id=reminder.mother_id,
            actor_id=user.id,
            event_type="reminder.updated",
            note=f"Updated by {user.display_name}",
            created_at=datetime.now(UTC),
        )
    )
    record_audit(
        db,
        actor_id=user.id,
        action="reminder.updated",
        resource_type="reminder",
        resource_id=str(reminder.id),
    )
    db.commit()
    db.refresh(reminder)
    hub.publish(str(reminder.mother_id), "reminder.updated", {"reminder_id": str(reminder.id)})
    return _reminder_out(db, reminder)


def _change_reminder_status(
    db: Session,
    reminder_id: uuid.UUID,
    user: User,
    new_status: str,
    event_type: str,
    note: str,
) -> ReminderOut:
    reminder = db.get(Reminder, reminder_id)
    if reminder is None:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    require_son_for_mother(db, user, reminder.mother_id)
    reminder.status = new_status
    reminder.updated_at = datetime.now(UTC)
    db.add(
        ReminderEvent(
            reminder_id=reminder.id,
            mother_id=reminder.mother_id,
            actor_id=user.id,
            event_type=event_type,
            note=note,
            created_at=datetime.now(UTC),
        )
    )
    record_audit(
        db,
        actor_id=user.id,
        action=event_type,
        resource_type="reminder",
        resource_id=str(reminder.id),
    )
    db.commit()
    db.refresh(reminder)
    hub.publish(str(reminder.mother_id), event_type, {"reminder_id": str(reminder.id), "status": new_status})
    return _reminder_out(db, reminder)


@router.post("/reminders/{reminder_id}/pause", response_model=ReminderOut)
def pause_reminder(reminder_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _change_reminder_status(db, reminder_id, user, "paused", "reminder.paused", f"Paused by {user.display_name}")


@router.post("/reminders/{reminder_id}/resume", response_model=ReminderOut)
def resume_reminder(reminder_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _change_reminder_status(db, reminder_id, user, "scheduled", "reminder.resumed", f"Resumed by {user.display_name}")


@router.post("/reminders/{reminder_id}/cancel", response_model=ReminderOut)
def cancel_reminder(reminder_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _change_reminder_status(db, reminder_id, user, "cancelled", "reminder.cancelled", f"Cancelled by {user.display_name}")


@router.post("/reminders/{reminder_id}/events", response_model=ReminderOut)
def record_reminder_voice_event(
    reminder_id: uuid.UUID,
    payload: ReminderVoiceEventCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    reminder = db.get(Reminder, reminder_id)
    if reminder is None:
        raise HTTPException(status_code=404, detail="Reminder not found.")
    require_mother_or_authorized_son(db, user, reminder.mother_id)

    # Validate session belongs to this mother if supplied
    if payload.voice_session_id is not None:
        vs = db.get(VoiceSession, payload.voice_session_id)
        if vs is None or vs.mother_id != reminder.mother_id:
            raise HTTPException(
                status_code=400,
                detail="Voice session does not belong to this mother account.",
            )

    # Idempotency check so duplicate events never duplicate acknowledgements/deliveries
    if payload.idempotency_key:
        dup = db.execute(
            select(ReminderEvent).where(ReminderEvent.idempotency_key == payload.idempotency_key)
        ).scalar_one_or_none()
        if dup is not None:
            return _reminder_out(db, reminder)

    now = datetime.now(UTC)
    if reminder.status in ("paused", "cancelled"):
        raise HTTPException(status_code=409, detail=f"Cannot record voice event for {reminder.status} reminder.")

    summary_map = {
        "reminder.delivered": f"Delivered reminder: {reminder.title}",
        "reminder.acknowledged": f"Mother acknowledged: {reminder.title}",
        "reminder.medicine_taken": f"Mother confirmed medicine taken: {reminder.title}",
        "reminder.not_completed": f"Mother has not completed: {reminder.title}",
        "reminder.repeat_requested": f"Mother asked to repeat: {reminder.title}",
        "reminder.unable_to_complete": f"Mother cannot complete: {reminder.title}",
    }

    if payload.event_type == "reminder.delivered":
        # CRITICAL RULE: Delivery NEVER marks a reminder acknowledged or medicine taken.
        reminder.delivery_attempts += 1
        reminder.last_delivered_at = now
        if reminder.status == "scheduled":
            reminder.status = "delivered"
    elif payload.event_type == "reminder.acknowledged":
        # CRITICAL RULE: Acknowledging a reminder does NOT prove medicine was taken.
        reminder.status = "acknowledged"
        reminder.last_acknowledged_at = now
        next_occ = _next_occurrence(_utc(reminder.scheduled_at) or now, reminder.recurrence_rule)
        reminder.next_delivery_at = next_occ
    elif payload.event_type == "reminder.medicine_taken":
        reminder.status = "acknowledged"
        reminder.last_acknowledged_at = reminder.last_acknowledged_at or now
        reminder.medicine_taken_confirmed_at = now
        next_occ = _next_occurrence(_utc(reminder.scheduled_at) or now, reminder.recurrence_rule)
        reminder.next_delivery_at = next_occ
    elif payload.event_type == "reminder.not_completed":
        reminder.status = "not_completed"
    elif payload.event_type == "reminder.unable_to_complete":
        reminder.status = "missed"
    # repeat_requested leaves current status unchanged

    reminder.updated_at = now
    db.add(
        ReminderEvent(
            reminder_id=reminder.id,
            mother_id=reminder.mother_id,
            voice_session_id=payload.voice_session_id,
            actor_id=user.id,
            event_type=payload.event_type,
            note=payload.note,
            idempotency_key=payload.idempotency_key,
            created_at=now,
        )
    )
    emit_activity(
        db,
        mother_id=reminder.mother_id,
        voice_session_id=payload.voice_session_id,
        event_type=payload.event_type,
        summary=summary_map[payload.event_type],
        consent_key="reminder_status_sharing",
        details={"reminder_id": str(reminder.id), "category": reminder.category},
    )
    record_audit(
        db,
        actor_id=user.id,
        action=payload.event_type,
        resource_type="reminder",
        resource_id=str(reminder.id),
    )
    db.commit()
    db.refresh(reminder)
    hub.publish(
        str(reminder.mother_id),
        payload.event_type,
        {"reminder_id": str(reminder.id), "status": reminder.status},
    )
    return _reminder_out(db, reminder)


# ---------------------------------------------------------------------------
# Dashboard overview summary
# ---------------------------------------------------------------------------

@router.get("/dashboard/summary")
def dashboard_summary(
    mother_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = require_mother_or_authorized_son(db, user, mother_id)
    mother = db.get(User, mother_id)
    consent = get_consent_map(db, mother_id)

    now = datetime.now(UTC)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    last_session = db.execute(
        select(VoiceSession)
        .where(VoiceSession.mother_id == mother_id)
        .order_by(desc(VoiceSession.created_at))
        .limit(1)
    ).scalar_one_or_none()

    interactions_today = db.execute(
        select(func.count(VoiceSession.id)).where(
            VoiceSession.mother_id == mother_id,
            VoiceSession.created_at >= day_start,
        )
    ).scalar() or 0

    reminders_visible = role == "mother" or consent.get("reminder_status_sharing", True)
    reminder_counts = {"pending": 0, "completed": 0, "missed": 0, "delivered": 0, "not_completed": 0}
    if reminders_visible:
        rows = db.execute(
            select(Reminder.status, func.count(Reminder.id))
            .where(Reminder.mother_id == mother_id)
            .group_by(Reminder.status)
        ).all()
        by_status = {s: c for s, c in rows}
        reminder_counts = {
            "pending": by_status.get("scheduled", 0) + by_status.get("delivered", 0),
            "completed": by_status.get("acknowledged", 0),
            "missed": by_status.get("missed", 0) + by_status.get("not_completed", 0),
            "delivered": by_status.get("delivered", 0),
            "not_completed": by_status.get("not_completed", 0),
        }

    activities_visible = role == "mother" or consent.get("activity_sharing", True)
    recent_actions: list[dict] = []
    if activities_visible:
        act_rows = db.execute(
            select(ActivityEvent)
            .where(ActivityEvent.mother_id == mother_id)
            .order_by(desc(ActivityEvent.created_at))
            .limit(8)
        ).scalars().all()
        recent_actions = [
            {
                "id": str(a.id),
                "event_type": a.event_type,
                "summary": a.summary,
                "created_at": (_utc(a.created_at) or now).isoformat(),
            }
            for a in act_rows
            if role == "mother" or consent.get(a.consent_key, False)
        ]

    safety_visible = role == "mother" or consent.get("safety_alert_sharing", True)
    open_safety_alerts = 0
    recent_alerts: list[dict] = []
    if safety_visible:
        open_safety_alerts = db.execute(
            select(func.count(SafetyAlert.id)).where(
                SafetyAlert.mother_id == mother_id,
                SafetyAlert.resolved_at.is_(None),
            )
        ).scalar() or 0
        alert_rows = db.execute(
            select(SafetyAlert)
            .where(SafetyAlert.mother_id == mother_id)
            .order_by(desc(SafetyAlert.created_at))
            .limit(5)
        ).scalars().all()
        recent_alerts = [
            {
                "id": str(al.id),
                "title": al.title,
                "severity": al.severity,
                "is_simulation": al.is_simulation,
                "follow_up_needed": al.follow_up_needed,
                "created_at": (_utc(al.created_at) or now).isoformat(),
            }
            for al in alert_rows
        ]

    recent_conversations_count = db.execute(
        select(func.count(VoiceSession.id)).where(VoiceSession.mother_id == mother_id)
    ).scalar() or 0

    return {
        "mother": {
            "id": str(mother_id),
            "display_name": mother.display_name if mother else "Mother",
            "timezone": mother.timezone if mother else "Asia/Kolkata",
            "last_active_at": _utc(mother.last_active_at).isoformat() if (mother and mother.last_active_at) else None,
            "connection_status": "active" if (last_session and last_session.ended_at is None and last_session.status == "active") else "offline",
        },
        "last_voice_session": {
            "id": str(last_session.id),
            "voqalize_session_id": last_session.voqalize_session_id,
            "status": last_session.status,
            "language": last_session.language,
            "created_at": (_utc(last_session.created_at) or now).isoformat(),
            "ended_at": _utc(last_session.ended_at).isoformat() if last_session.ended_at else None,
        } if last_session else None,
        "interactions_today": interactions_today,
        "recent_conversations_count": recent_conversations_count,
        "reminders": reminder_counts,
        "open_safety_alerts": open_safety_alerts,
        "recent_alerts": recent_alerts,
        "recent_actions": recent_actions,
        "consent": consent,
        "updated_at": now.isoformat(),
    }


# ---------------------------------------------------------------------------
# Activity timeline (paginated, consent-filtered)
# ---------------------------------------------------------------------------

@router.get("/activity")
def list_activity(
    mother_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = require_mother_or_authorized_son(db, user, mother_id)
    consent = get_consent_map(db, mother_id)
    if role == "son" and not consent.get("activity_sharing", True):
        return {"items": [], "page": page, "page_size": page_size, "total": 0, "sharing_enabled": False}

    allowed_keys = list(CONSENT_KEYS) if role == "mother" else [k for k, v in consent.items() if v]
    if not allowed_keys:
        return {"items": [], "page": page, "page_size": page_size, "total": 0, "sharing_enabled": False}

    base_stmt = select(ActivityEvent).where(
        ActivityEvent.mother_id == mother_id,
        ActivityEvent.consent_key.in_(allowed_keys),
    )
    total = db.execute(select(func.count()).select_from(base_stmt.subquery())).scalar() or 0
    rows = db.execute(
        base_stmt.order_by(desc(ActivityEvent.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).scalars().all()
    items = [
        ActivityEventOut(
            id=r.id,
            mother_id=r.mother_id,
            voice_session_id=r.voice_session_id,
            event_type=r.event_type,
            summary=r.summary,
            consent_key=r.consent_key,
            created_at=_utc(r.created_at) or datetime.now(UTC),
        )
        for r in rows
    ]
    return {"items": items, "page": page, "page_size": page_size, "total": total, "sharing_enabled": True}


# ---------------------------------------------------------------------------
# Conversations (paginated, date/language filters, transcript consent-gated)
# ---------------------------------------------------------------------------

@router.get("/conversations")
def list_conversations(
    mother_id: uuid.UUID,
    language: str | None = Query(default=None),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = require_mother_or_authorized_son(db, user, mother_id)
    consent = get_consent_map(db, mother_id)
    transcript_allowed = role == "mother" or consent.get("conversation_transcript_sharing", False)

    stmt = select(VoiceSession).where(VoiceSession.mother_id == mother_id)
    if language:
        lang_clean = language.strip()
        if lang_clean in ("kn", "hi", "en"):
            stmt = stmt.where(VoiceSession.language.startswith(lang_clean))
        else:
            stmt = stmt.where(VoiceSession.language == lang_clean)
    if date_from:
        stmt = stmt.where(VoiceSession.created_at >= datetime.fromisoformat(date_from).replace(tzinfo=UTC))
    if date_to:
        stmt = stmt.where(VoiceSession.created_at <= datetime.fromisoformat(date_to).replace(tzinfo=UTC) + timedelta(days=1))

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar() or 0
    sessions = db.execute(
        stmt.order_by(desc(VoiceSession.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).scalars().all()

    items: list[ConversationSessionOut] = []
    for sess in sessions:
        meta = db.execute(
            select(ConversationMetadata).where(ConversationMetadata.voice_session_id == sess.id)
        ).scalar_one_or_none()
        turns_out: list[ConversationTurnOut] = []
        turn_rows = db.execute(
            select(ConversationTurn)
            .where(ConversationTurn.voice_session_id == sess.id)
            .order_by(ConversationTurn.created_at.asc())
        ).scalars().all()
        for t in turn_rows:
            actions = json.loads(t.actions_json) if t.actions_json else []
            turns_out.append(
                ConversationTurnOut(
                    id=t.id,
                    voice_session_id=t.voice_session_id,
                    speaker=t.speaker,
                    text=t.text if transcript_allowed else None,
                    language=t.language,
                    actions=actions,
                    created_at=_utc(t.created_at) or datetime.now(UTC),
                    transcript_restricted=not transcript_allowed,
                )
            )
        items.append(
            ConversationSessionOut(
                id=sess.id,
                voqalize_session_id=sess.voqalize_session_id,
                status=sess.status,
                language=sess.language,
                created_at=_utc(sess.created_at) or datetime.now(UTC),
                ended_at=_utc(sess.ended_at),
                summary=meta.summary if (meta and transcript_allowed) else None,
                transcript_sharing_enabled=transcript_allowed,
                turns=turns_out,
            )
        )
    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "transcript_sharing_enabled": transcript_allowed,
    }


@router.post("/conversations/turns", status_code=201)
def record_conversation_turn(
    payload: ConversationTurnCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role != "mother":
        raise HTTPException(status_code=403, detail="Only mother voice sessions may record turns.")
    vs_id = payload.voice_session_id
    created_new_session = False
    if vs_id is None:
        vs = VoiceSession(
            voqalize_session_id=f"local-{uuid.uuid4()}",
            mother_id=user.id,
            status="active",
            language=payload.language,
            created_at=datetime.now(UTC),
        )
        db.add(vs)
        db.flush()
        vs_id = vs.id
        created_new_session = True
    else:
        vs = db.get(VoiceSession, vs_id)
        if vs is None or vs.mother_id != user.id:
            raise HTTPException(status_code=400, detail="Invalid voice session.")
    turn = ConversationTurn(
        voice_session_id=vs_id,
        mother_id=user.id,
        speaker=payload.speaker,
        text=payload.text,
        language=payload.language,
        created_at=datetime.now(UTC),
    )
    user.last_active_at = datetime.now(UTC)
    db.add(turn)
    if created_new_session:
        emit_activity(
            db,
            mother_id=user.id,
            voice_session_id=vs_id,
            event_type="voice.conversation_started",
            summary="Started a voice conversation with Sakhie",
            consent_key="activity_sharing",
            details={"language": payload.language},
        )
    db.commit()
    db.refresh(turn)
    hub.publish(str(user.id), "conversation.turn", {"voice_session_id": str(vs_id), "speaker": payload.speaker})
    hub.publish(str(user.id), "conversation.turn", {"voice_session_id": str(vs_id)})
    return {"id": str(turn.id), "voice_session_id": str(vs_id)}


# ---------------------------------------------------------------------------
# Safety centre
# ---------------------------------------------------------------------------

@router.get("/safety/alerts", response_model=list[SafetyAlertOut])
def list_safety_alerts(
    mother_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = require_mother_or_authorized_son(db, user, mother_id)
    if role == "son" and not get_consent_map(db, mother_id).get("safety_alert_sharing", True):
        raise HTTPException(status_code=403, detail="Mother has disabled safety alert sharing.")
    rows = db.execute(
        select(SafetyAlert)
        .where(SafetyAlert.mother_id == mother_id)
        .order_by(desc(SafetyAlert.created_at))
    ).scalars().all()
    return [
        SafetyAlertOut(
            id=r.id,
            mother_id=r.mother_id,
            voice_session_id=r.voice_session_id,
            alert_type=r.alert_type,
            severity=r.severity,
            title=r.title,
            detected_summary=r.detected_summary,
            action_taken=r.action_taken,
            follow_up_needed=r.follow_up_needed,
            is_simulation=r.is_simulation,
            resolved_at=_utc(r.resolved_at),
            created_at=_utc(r.created_at) or datetime.now(UTC),
        )
        for r in rows
    ]


@router.post("/safety/alerts", response_model=SafetyAlertOut, status_code=201)
def create_safety_alert(
    payload: SafetyAlertCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_mother_or_authorized_son(db, user, payload.mother_id)
    alert = SafetyAlert(
        mother_id=payload.mother_id,
        voice_session_id=payload.voice_session_id,
        alert_type=payload.alert_type,
        severity=payload.severity,
        title=payload.title.strip(),
        detected_summary=payload.detected_summary.strip(),
        action_taken=payload.action_taken.strip(),
        follow_up_needed=payload.follow_up_needed,
        is_simulation=payload.is_simulation,
        created_at=datetime.now(UTC),
    )
    db.add(alert)
    db.flush()
    emit_activity(
        db,
        mother_id=payload.mother_id,
        voice_session_id=payload.voice_session_id,
        event_type="safety.alert_created",
        summary=f"{'[SIMULATION] ' if payload.is_simulation else ''}{payload.title}",
        consent_key="safety_alert_sharing",
        details={"severity": payload.severity, "is_simulation": payload.is_simulation},
    )
    record_audit(
        db,
        actor_id=user.id,
        action="safety.alert_created",
        resource_type="safety_alert",
        resource_id=str(alert.id),
        details={"severity": payload.severity, "is_simulation": payload.is_simulation},
    )
    db.commit()
    db.refresh(alert)
    hub.publish(str(payload.mother_id), "safety.alert_created", {"alert_id": str(alert.id), "severity": alert.severity})
    return SafetyAlertOut(
        id=alert.id,
        mother_id=alert.mother_id,
        voice_session_id=alert.voice_session_id,
        alert_type=alert.alert_type,
        severity=alert.severity,
        title=alert.title,
        detected_summary=alert.detected_summary,
        action_taken=alert.action_taken,
        follow_up_needed=alert.follow_up_needed,
        is_simulation=alert.is_simulation,
        resolved_at=_utc(alert.resolved_at),
        created_at=_utc(alert.created_at) or datetime.now(UTC),
    )


@router.post("/safety/alerts/{alert_id}/resolve", response_model=SafetyAlertOut)
def resolve_safety_alert(
    alert_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alert = db.get(SafetyAlert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Safety alert not found.")
    require_son_for_mother(db, user, alert.mother_id)
    alert.resolved_at = datetime.now(UTC)
    alert.follow_up_needed = False
    record_audit(
        db,
        actor_id=user.id,
        action="safety.alert_resolved",
        resource_type="safety_alert",
        resource_id=str(alert.id),
    )
    db.commit()
    db.refresh(alert)
    hub.publish(str(alert.mother_id), "safety.alert_resolved", {"alert_id": str(alert.id)})
    return SafetyAlertOut(
        id=alert.id,
        mother_id=alert.mother_id,
        voice_session_id=alert.voice_session_id,
        alert_type=alert.alert_type,
        severity=alert.severity,
        title=alert.title,
        detected_summary=alert.detected_summary,
        action_taken=alert.action_taken,
        follow_up_needed=alert.follow_up_needed,
        is_simulation=alert.is_simulation,
        resolved_at=_utc(alert.resolved_at),
        created_at=_utc(alert.created_at) or datetime.now(UTC),
    )


# ---------------------------------------------------------------------------
# Audit events (authorized reads for transparency)
# ---------------------------------------------------------------------------

@router.get("/audit-events")
def list_audit_events(
    mother_id: uuid.UUID,
    limit: int = Query(default=25, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_mother_or_authorized_son(db, user, mother_id)
    rows = db.execute(
        select(AuditEvent)
        .where(
            (AuditEvent.actor_id == mother_id)
            | (AuditEvent.resource_id == str(mother_id))
            | (AuditEvent.actor_id == user.id)
        )
        .order_by(desc(AuditEvent.created_at))
        .limit(limit)
    ).scalars().all()
    return [
        {
            "id": str(r.id),
            "actor_id": str(r.actor_id) if r.actor_id else None,
            "action": r.action,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "created_at": (_utc(r.created_at) or datetime.now(UTC)).isoformat(),
        }
        for r in rows
    ]


# ---------------------------------------------------------------------------
# Real-time Server-Sent Events stream
# ---------------------------------------------------------------------------

@router.get("/events/stream")
async def event_stream(
    mother_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_mother_or_authorized_son(db, user, mother_id)
    key = str(mother_id)
    queue = hub.subscribe(key)

    async def generator():
        try:
            yield f"data: {json.dumps({'event': 'connected', 'mother_id': key, 'timestamp': datetime.now(UTC).isoformat()})}\n\n"
            while True:
                try:
                    msg = await asyncio.wait_for(queue.get(), timeout=20)
                    yield f"data: {json.dumps(msg)}\n\n"
                except TimeoutError:
                    yield f": heartbeat {datetime.now(UTC).isoformat()}\n\n"
        finally:
            hub.unsubscribe(key, queue)

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
