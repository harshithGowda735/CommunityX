import re
import uuid
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from db import get_db
from events import hub
from models import Memory, MemoryEvent, User, VoiceSession
from security import (
    emit_activity,
    get_consent_map,
    get_current_user,
    record_audit,
    require_mother_or_authorized_son,
)

router = APIRouter(prefix="/api/v1/memories", tags=["memories"])

MemoryCategory = Literal[
    "preference",
    "daily_routine",
    "family_relationship",
    "important_date",
    "personal_context",
    "frequent_topic",
]

MemoryConfidence = Literal["confirmed", "needs_confirmation", "uncertain"]

STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "have", "has",
    "usually", "like", "likes", "love", "loves", "prefer", "prefers",
    "enjoy", "enjoys", "amma", "mother", "you", "your", "after", "before",
    "about", "into", "very", "what", "when", "does", "stopped", "stop",
    "no", "not", "longer", "never", "always", "often", "every", "day",
}

NEGATION_WORDS = ("stopped", "stop ", "no longer", "don't", "do not", "hate", "dislike", "quit", "avoid")


def _utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def _normalize_text(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def _keywords(text: str) -> set[str]:
    return {w for w in _normalize_text(text).split() if len(w) > 2 and w not in STOP_WORDS}


def _has_negation(text: str) -> bool:
    low = text.lower()
    return any(n in low for n in NEGATION_WORDS)


class MemoryCandidateCreate(BaseModel):
    mother_id: uuid.UUID
    category: MemoryCategory = "preference"
    content: str = Field(min_length=3, max_length=600)
    confidence: MemoryConfidence = "needs_confirmation"
    source_session_id: uuid.UUID | None = None
    source_note: str | None = Field(default=None, max_length=500)
    shared_with_family: bool = True


class MemoryConfirmRequest(BaseModel):
    note: str | None = Field(default=None, max_length=300)
    supersede_existing: bool = True


class MemoryUpdateRequest(BaseModel):
    content: str | None = Field(default=None, min_length=3, max_length=600)
    category: MemoryCategory | None = None
    shared_with_family: bool | None = None
    note: str | None = Field(default=None, max_length=300)


class MemoryForgetRequest(BaseModel):
    confirmed: bool = False
    note: str | None = Field(default=None, max_length=300)


def _memory_event_out(e: MemoryEvent) -> dict:
    return {
        "id": str(e.id),
        "memory_id": str(e.memory_id),
        "event_type": e.event_type,
        "previous_content": e.previous_content,
        "note": e.note,
        "created_at": (_utc(e.created_at) or datetime.now(UTC)).isoformat(),
    }


def _memory_out(db: Session, m: Memory, include_events: bool = False, include_internal: bool = True) -> dict:
    data = {
        "id": str(m.id),
        "mother_id": str(m.mother_id),
        "category": m.category,
        "content": m.content,
        "status": m.status,
        "shared_with_family": m.shared_with_family,
        "source_note": m.source_note,
        "supersedes_id": str(m.supersedes_id) if m.supersedes_id else None,
        "version": m.version,
        "last_confirmed_at": _utc(m.last_confirmed_at).isoformat() if m.last_confirmed_at else None,
        "created_at": (_utc(m.created_at) or datetime.now(UTC)).isoformat(),
        "updated_at": (_utc(m.updated_at) or datetime.now(UTC)).isoformat(),
    }
    if include_internal:
        data["confidence"] = m.confidence
    if include_events:
        rows = db.execute(
            select(MemoryEvent)
            .where(MemoryEvent.memory_id == m.id)
            .order_by(desc(MemoryEvent.created_at))
        ).scalars().all()
        data["events"] = [_memory_event_out(r) for r in rows]
    return data


def _require_mother_owner(user: User, mother_id: uuid.UUID) -> None:
    if user.role != "mother" or user.id != mother_id:
        raise HTTPException(
            status_code=403,
            detail="Only the mother may create, confirm, edit, archive, or forget her memories.",
        )


@router.get("")
def list_memories(
    mother_id: uuid.UUID,
    category: str | None = Query(default=None),
    status: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = require_mother_or_authorized_son(db, user, mother_id)
    sharing_enabled = True
    if role == "son":
        consent = get_consent_map(db, mother_id)
        sharing_enabled = bool(consent.get("memory_sharing", False))
        if not sharing_enabled:
            return {"items": [], "sharing_enabled": False}

    stmt = select(Memory).where(Memory.mother_id == mother_id, Memory.status != "deleted")
    if role == "son":
        stmt = stmt.where(Memory.shared_with_family.is_(True))
    if category:
        stmt = stmt.where(Memory.category == category)
    if status:
        stmt = stmt.where(Memory.status == status)
    rows = db.execute(stmt.order_by(desc(Memory.updated_at))).scalars().all()
    return {
        "items": [_memory_out(db, r, include_events=True, include_internal=(role == "mother")) for r in rows],
        "sharing_enabled": sharing_enabled,
    }


@router.get("/pending")
def list_pending_memories(
    mother_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = require_mother_or_authorized_son(db, user, mother_id)
    if role == "son" and not get_consent_map(db, mother_id).get("memory_sharing", False):
        return {"items": [], "sharing_enabled": False}

    stmt = select(Memory).where(Memory.mother_id == mother_id, Memory.status == "pending")
    if role == "son":
        stmt = stmt.where(Memory.shared_with_family.is_(True))
    rows = db.execute(stmt.order_by(desc(Memory.created_at))).scalars().all()
    return {
        "items": [_memory_out(db, r, include_events=False, include_internal=False) for r in rows],
        "sharing_enabled": True,
    }


@router.get("/insights")
def memory_insights(
    mother_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = require_mother_or_authorized_son(db, user, mother_id)
    if role == "son" and not get_consent_map(db, mother_id).get("memory_sharing", False):
        return {
            "sharing_enabled": False,
            "total": 0,
            "by_status": {},
            "by_category": {},
        }

    stmt = select(Memory).where(Memory.mother_id == mother_id, Memory.status != "deleted")
    if role == "son":
        stmt = stmt.where(Memory.shared_with_family.is_(True))
    rows = db.execute(stmt).scalars().all()
    by_status: dict[str, int] = {}
    by_category: dict[str, int] = {}
    for m in rows:
        by_status[m.status] = by_status.get(m.status, 0) + 1
        by_category[m.category] = by_category.get(m.category, 0) + 1
    return {
        "sharing_enabled": True,
        "total": len(rows),
        "by_status": by_status,
        "by_category": by_category,
    }


@router.get("/retrieve")
def retrieve_relevant_memories(
    mother_id: uuid.UUID,
    query: str = Query(min_length=1, max_length=400),
    limit: int = Query(default=3, ge=1, le=10),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Minimal contextual retrieval of CONFIRMED memories only."""
    role = require_mother_or_authorized_son(db, user, mother_id)
    if role == "son" and not get_consent_map(db, mother_id).get("memory_sharing", False):
        return {"items": []}

    q_words = _keywords(query)
    if not q_words:
        return {"items": []}

    stmt = select(Memory).where(
        Memory.mother_id == mother_id,
        Memory.status == "confirmed",
    )
    if role == "son":
        stmt = stmt.where(Memory.shared_with_family.is_(True))
    candidates = db.execute(stmt).scalars().all()

    scored: list[tuple[int, Memory]] = []
    for m in candidates:
        m_words = _keywords(m.content) | _keywords(m.category.replace("_", " "))
        overlap = len(q_words & m_words)
        if overlap > 0:
            scored.append((overlap, m))

    scored.sort(key=lambda pair: (pair[0], _utc(pair[1].last_confirmed_at) or datetime.min.replace(tzinfo=UTC)), reverse=True)
    top = [m for _, m in scored[:limit]]
    return {"items": [_memory_out(db, m, include_events=False, include_internal=False) for m in top]}


@router.post("/candidates", status_code=201)
def create_memory_candidate(
    payload: MemoryCandidateCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_mother_owner(user, payload.mother_id)
    if payload.source_session_id is not None:
        vs = db.get(VoiceSession, payload.source_session_id)
        if vs is None or vs.mother_id != payload.mother_id:
            raise HTTPException(status_code=400, detail="Invalid source voice session.")

    normalized = _normalize_text(payload.content)
    new_words = _keywords(payload.content)
    new_neg = _has_negation(payload.content)

    existing_active = db.execute(
        select(Memory).where(
            Memory.mother_id == payload.mother_id,
            Memory.status.in_(("confirmed", "pending")),
        )
    ).scalars().all()

    contradiction_of: Memory | None = None
    for ex in existing_active:
        if ex.normalized_key == normalized:
            return {
                "duplicate": True,
                "contradiction_of_id": None,
                "needs_confirmation": ex.status == "pending",
                "memory": _memory_out(db, ex, include_events=False),
            }
        ex_words = _keywords(ex.content)
        overlap = new_words & ex_words
        if overlap and new_neg != _has_negation(ex.content) and ex.status == "confirmed":
            contradiction_of = ex

    now = datetime.now(UTC)
    mem = Memory(
        mother_id=payload.mother_id,
        category=payload.category,
        content=payload.content.strip(),
        normalized_key=normalized[:180],
        # CRITICAL: Always start as pending — never silently write confirmed facts!
        status="pending",
        confidence="uncertain" if contradiction_of else payload.confidence,
        shared_with_family=payload.shared_with_family,
        source_session_id=payload.source_session_id,
        source_note=payload.source_note,
        supersedes_id=contradiction_of.id if contradiction_of else None,
        version=1,
        created_at=now,
        updated_at=now,
    )
    db.add(mem)
    db.flush()
    db.add(
        MemoryEvent(
            memory_id=mem.id,
            mother_id=payload.mother_id,
            actor_id=user.id,
            event_type="memory.contradiction_detected" if contradiction_of else "memory.candidate_created",
            previous_content=contradiction_of.content if contradiction_of else None,
            note=payload.source_note,
            created_at=now,
        )
    )
    record_audit(
        db,
        actor_id=user.id,
        action="memory.candidate_created",
        resource_type="memory",
        resource_id=str(mem.id),
        details={"category": mem.category, "contradiction": bool(contradiction_of)},
    )
    db.commit()
    db.refresh(mem)
    hub.publish(str(payload.mother_id), "memory.candidate_created", {"memory_id": str(mem.id)})
    return {
        "duplicate": False,
        "contradiction_of_id": str(contradiction_of.id) if contradiction_of else None,
        "needs_confirmation": True,
        "memory": _memory_out(db, mem, include_events=True),
    }


@router.get("/{memory_id}")
def get_memory(
    memory_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mem = db.get(Memory, memory_id)
    if mem is None or mem.status == "deleted":
        raise HTTPException(status_code=404, detail="Memory not found.")
    role = require_mother_or_authorized_son(db, user, mem.mother_id)
    if role == "son":
        if not get_consent_map(db, mem.mother_id).get("memory_sharing", False) or not mem.shared_with_family:
            raise HTTPException(status_code=403, detail="Memory is private.")
    return _memory_out(db, mem, include_events=True, include_internal=(role == "mother"))


@router.post("/{memory_id}/confirm")
def confirm_memory(
    memory_id: uuid.UUID,
    payload: MemoryConfirmRequest = MemoryConfirmRequest(),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mem = db.get(Memory, memory_id)
    if mem is None or mem.status == "deleted":
        raise HTTPException(status_code=404, detail="Memory not found.")
    _require_mother_owner(user, mem.mother_id)

    now = datetime.now(UTC)
    if payload.supersede_existing and mem.supersedes_id is not None:
        old = db.get(Memory, mem.supersedes_id)
        if old is not None and old.status == "confirmed":
            old.status = "superseded"
            old.updated_at = now
            db.add(
                MemoryEvent(
                    memory_id=old.id,
                    mother_id=old.mother_id,
                    actor_id=user.id,
                    event_type="memory.superseded",
                    previous_content=old.content,
                    note=f"Superseded by confirmed memory {mem.id}",
                    created_at=now,
                )
            )

    mem.status = "confirmed"
    mem.confidence = "confirmed"
    mem.last_confirmed_at = now
    mem.updated_at = now
    db.add(
        MemoryEvent(
            memory_id=mem.id,
            mother_id=mem.mother_id,
            actor_id=user.id,
            event_type="memory.confirmed",
            note=payload.note or "Confirmed by mother",
            created_at=now,
        )
    )
    emit_activity(
        db,
        mother_id=mem.mother_id,
        event_type="memory.confirmed",
        summary=f"Mother confirmed a {mem.category.replace('_', ' ')} memory.",
        consent_key="memory_sharing",
        details={"memory_id": str(mem.id)},
    )
    record_audit(
        db,
        actor_id=user.id,
        action="memory.confirmed",
        resource_type="memory",
        resource_id=str(mem.id),
    )
    db.commit()
    db.refresh(mem)
    hub.publish(str(mem.mother_id), "memory.confirmed", {"memory_id": str(mem.id)})
    return _memory_out(db, mem, include_events=True)


@router.patch("/{memory_id}")
def update_memory(
    memory_id: uuid.UUID,
    payload: MemoryUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mem = db.get(Memory, memory_id)
    if mem is None or mem.status == "deleted":
        raise HTTPException(status_code=404, detail="Memory not found.")
    _require_mother_owner(user, mem.mother_id)

    previous_content = mem.content
    now = datetime.now(UTC)
    if payload.content is not None:
        mem.content = payload.content.strip()
        mem.normalized_key = _normalize_text(mem.content)[:180]
        mem.version += 1
        mem.status = "confirmed"
        mem.confidence = "confirmed"
        mem.last_confirmed_at = now
    if payload.category is not None:
        mem.category = payload.category
    if payload.shared_with_family is not None:
        mem.shared_with_family = payload.shared_with_family
    mem.updated_at = now
    db.add(
        MemoryEvent(
            memory_id=mem.id,
            mother_id=mem.mother_id,
            actor_id=user.id,
            event_type="memory.corrected",
            previous_content=previous_content,
            note=payload.note or "Corrected by mother",
            created_at=now,
        )
    )
    record_audit(
        db,
        actor_id=user.id,
        action="memory.corrected",
        resource_type="memory",
        resource_id=str(mem.id),
        details={"version": mem.version},
    )
    db.commit()
    db.refresh(mem)
    hub.publish(str(mem.mother_id), "memory.corrected", {"memory_id": str(mem.id)})
    return _memory_out(db, mem, include_events=True)


@router.post("/{memory_id}/archive")
def archive_memory(
    memory_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mem = db.get(Memory, memory_id)
    if mem is None or mem.status == "deleted":
        raise HTTPException(status_code=404, detail="Memory not found.")
    _require_mother_owner(user, mem.mother_id)
    now = datetime.now(UTC)
    mem.status = "archived"
    mem.updated_at = now
    db.add(
        MemoryEvent(
            memory_id=mem.id,
            mother_id=mem.mother_id,
            actor_id=user.id,
            event_type="memory.archived",
            note="Archived by mother",
            created_at=now,
        )
    )
    record_audit(db, actor_id=user.id, action="memory.archived", resource_type="memory", resource_id=str(mem.id))
    db.commit()
    db.refresh(mem)
    hub.publish(str(mem.mother_id), "memory.archived", {"memory_id": str(mem.id)})
    return _memory_out(db, mem, include_events=True)


@router.post("/{memory_id}/forget")
def forget_memory(
    memory_id: uuid.UUID,
    payload: MemoryForgetRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mem = db.get(Memory, memory_id)
    if mem is None or mem.status == "deleted":
        raise HTTPException(status_code=404, detail="Memory not found.")
    _require_mother_owner(user, mem.mother_id)
    if not payload.confirmed:
        raise HTTPException(
            status_code=400,
            detail="Explicit confirmation is required before forgetting a memory.",
        )
    now = datetime.now(UTC)
    mem.status = "deleted"
    mem.deleted_at = now
    mem.updated_at = now
    db.add(
        MemoryEvent(
            memory_id=mem.id,
            mother_id=mem.mother_id,
            actor_id=user.id,
            event_type="memory.forgotten",
            previous_content=mem.content,
            note=payload.note or "Deleted upon mother's explicit confirmation",
            created_at=now,
        )
    )
    record_audit(db, actor_id=user.id, action="memory.forgotten", resource_type="memory", resource_id=str(mem.id))
    db.commit()
    hub.publish(str(mem.mother_id), "memory.forgotten", {"memory_id": str(mem.id)})
    return {"id": str(mem.id), "status": "deleted"}
