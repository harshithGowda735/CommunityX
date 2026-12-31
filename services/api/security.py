import hashlib
import hmac
import json
import os
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import Depends, Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from db import get_db
from models import (
    ActivityEvent,
    AuditEvent,
    AuthSession,
    ConsentPreference,
    FamilyRelationship,
    User,
)

CONSENT_KEYS = (
    "conversation_transcript_sharing",
    "activity_sharing",
    "reminder_status_sharing",
    "safety_alert_sharing",
    "voice_note_sharing",
    "memory_sharing",
    "reminder_call_consent",
)

DEFAULT_CONSENT = {
    "conversation_transcript_sharing": False,
    "activity_sharing": True,
    "reminder_status_sharing": True,
    "safety_alert_sharing": True,
    "voice_note_sharing": False,
    "memory_sharing": True,
    "reminder_call_consent": False,
}

SESSION_TTL_HOURS = int(os.environ.get("SAKHIE_SESSION_TTL_HOURS", "24"))


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str | None) -> bool:
    if not stored_hash or not stored_hash.startswith("scrypt$"):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 3:
        return False
    _, salt_hex, expected_hex = parts
    salt = bytes.fromhex(salt_hex)
    expected = bytes.fromhex(expected_hex)
    actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return hmac.compare_digest(actual, expected)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_auth_session(db: Session, user: User) -> tuple[str, datetime]:
    raw_token = f"sk_{secrets.token_urlsafe(32)}"
    expires_at = datetime.now(UTC) + timedelta(hours=SESSION_TTL_HOURS)
    db.add(
        AuthSession(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=expires_at,
        )
    )
    user.last_active_at = datetime.now(UTC)
    db.commit()
    return raw_token, expires_at


def _extract_bearer_token(
    authorization: str | None = Header(default=None),
    token: str | None = Query(default=None),
) -> str:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    if token:
        return token.strip()
    raise HTTPException(status_code=401, detail="Authentication required")


def get_current_user(
    raw_token: str = Depends(_extract_bearer_token),
    db: Session = Depends(get_db),
) -> User:
    token_digest = hash_token(raw_token)
    auth_session = db.execute(
        select(AuthSession).where(AuthSession.token_hash == token_digest)
    ).scalar_one_or_none()
    if auth_session is None or auth_session.revoked_at is not None:
        raise HTTPException(status_code=401, detail="Invalid or revoked session token")
    expires_at = auth_session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if expires_at <= datetime.now(UTC):
        raise HTTPException(status_code=401, detail="Session token expired")
    user = db.get(User, auth_session.user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user


CAREGIVER_ROLES = ("son", "daughter")


def require_son_for_mother(db: Session, actor: User, mother_id: uuid.UUID) -> FamilyRelationship:
    if actor.role not in CAREGIVER_ROLES:
        raise HTTPException(
            status_code=403,
            detail="Only an authorized son or daughter account may manage reminders.",
        )
    rel = db.execute(
        select(FamilyRelationship).where(
            FamilyRelationship.mother_id == mother_id,
            FamilyRelationship.family_id == actor.id,
            FamilyRelationship.status == "accepted",
        )
    ).scalar_one_or_none()
    if rel is None:
        raise HTTPException(
            status_code=403,
            detail="No accepted family relationship exists for this mother account.",
        )
    return rel


def require_mother_or_authorized_son(db: Session, actor: User, mother_id: uuid.UUID) -> str:
    if actor.role == "mother":
        if actor.id != mother_id:
            raise HTTPException(status_code=403, detail="Access denied.")
        return "mother"
    if actor.role in CAREGIVER_ROLES:
        require_son_for_mother(db, actor, mother_id)
        return "son"
    raise HTTPException(status_code=403, detail="Access denied.")


def ensure_default_consents(db: Session, mother_id: uuid.UUID) -> None:
    existing = {
        row.key: row
        for row in db.execute(
            select(ConsentPreference).where(ConsentPreference.user_id == mother_id)
        ).scalars()
    }
    changed = False
    for key in CONSENT_KEYS:
        if key not in existing:
            db.add(
                ConsentPreference(
                    user_id=mother_id,
                    key=key,
                    enabled=DEFAULT_CONSENT[key],
                    updated_at=datetime.now(UTC),
                )
            )
            changed = True
    if changed:
        db.commit()


def get_consent_map(db: Session, mother_id: uuid.UUID) -> dict[str, bool]:
    ensure_default_consents(db, mother_id)
    rows = db.execute(
        select(ConsentPreference).where(ConsentPreference.user_id == mother_id)
    ).scalars()
    result = dict(DEFAULT_CONSENT)
    for row in rows:
        result[row.key] = bool(row.enabled)
    return result


def record_audit(
    db: Session,
    *,
    actor_id: uuid.UUID | None,
    action: str,
    resource_type: str,
    resource_id: str,
    details: dict | None = None,
) -> AuditEvent:
    event = AuditEvent(
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details_json=json.dumps(details) if details else None,
        created_at=datetime.now(UTC),
    )
    db.add(event)
    return event


def emit_activity(
    db: Session,
    *,
    mother_id: uuid.UUID,
    event_type: str,
    summary: str,
    consent_key: str = "activity_sharing",
    voice_session_id: uuid.UUID | None = None,
    details: dict | None = None,
) -> ActivityEvent:
    activity = ActivityEvent(
        mother_id=mother_id,
        voice_session_id=voice_session_id,
        event_type=event_type,
        summary=summary,
        consent_key=consent_key,
        details_json=json.dumps(details) if details else None,
        created_at=datetime.now(UTC),
    )
    db.add(activity)
    return activity
