import json
import re
import uuid
from datetime import UTC, datetime
from typing import Any, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from db import get_db
from events import hub
from models import ActionExecution, User, VoiceSession
from security import (
    emit_activity,
    get_consent_map,
    get_current_user,
    record_audit,
    require_mother_or_authorized_son,
)

router = APIRouter(prefix="/api/v1/actions", tags=["actions"])

AllowedActionType = Literal[
    "music.play",
    "music.pause",
    "music.resume",
    "music.stop",
    "media.play",
    "media.pause",
    "media.stop",
    "media.next",
    "media.previous",
    "media.volume_set",
    "app.open",
    "app.return_to_sakhie",
    "android.navigation_back",
    "android.scroll",
    "accessibility.click",
    "travel.open_uber",
    "assistant.help",
    "family.call_request",
]

ALLOWED_APP_TARGETS = {
    "youtube", "yt", "com.google.android.youtube",
    "whatsapp", "wa", "com.whatsapp",
    "spotify", "com.spotify.music",
    "youtube music", "yt music", "com.google.android.apps.youtube.music",
    "camera", "com.android.camera", "com.android.camera2",
    "settings", "com.android.settings",
    "clock", "alarm", "com.android.deskclock", "com.google.android.deskclock",
    "phonepe", "com.phonepe.app",
    "google pay", "gpay", "com.google.android.apps.nbu.paisa.user",
}

FINANCIAL_BLOCKED_PACKAGES = {
    "com.phonepe.app",
    "com.google.android.apps.nbu.paisa.user",
    "net.one97.paytm",
    "in.org.npci.upiapp",
}

CONSEQUENTIAL_ACTIONS = {"family.call_request"}

DeviceReportStatus = Literal[
    "loading",
    "playing",
    "paused",
    "stopped",
    "completed",
    "failed",
]


def _utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


class ActionProposeRequest(BaseModel):
    mother_id: uuid.UUID
    action_type: AllowedActionType
    arguments: dict[str, Any] = Field(default_factory=dict)
    voice_session_id: uuid.UUID | None = None
    idempotency_key: str | None = Field(default=None, max_length=128)


class ActionStatusUpdateRequest(BaseModel):
    status: DeviceReportStatus
    result_detail: str | None = Field(default=None, max_length=500)


def _action_out(a: ActionExecution) -> dict[str, Any]:
    return {
        "id": str(a.id),
        "mother_id": str(a.mother_id),
        "requested_by_id": str(a.requested_by_id),
        "voice_session_id": str(a.voice_session_id) if a.voice_session_id else None,
        "action_type": a.action_type,
        "arguments": json.loads(a.arguments_json or "{}"),
        "authorization_result": a.authorization_result,
        "confirmation_required": a.confirmation_required,
        "confirmed_at": _utc(a.confirmed_at).isoformat() if a.confirmed_at else None,
        "status": a.status,
        "result_detail": a.result_detail,
        "audit_event_id": str(a.audit_event_id) if a.audit_event_id else None,
        "created_at": (_utc(a.created_at) or datetime.now(UTC)).isoformat(),
        "updated_at": (_utc(a.updated_at) or datetime.now(UTC)).isoformat(),
    }


_VIDEO_ID_RE = re.compile(r'"videoId":"([A-Za-z0-9_-]{11})"')


def _resolve_youtube_video_id(query: str) -> str | None:
    try:
        r = httpx.get(
            "https://www.youtube.com/results",
            params={"search_query": query},
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                )
            },
            timeout=6,
        )
        if r.status_code == 200:
            match = _VIDEO_ID_RE.search(r.text)
            if match:
                return match.group(1)
    except Exception:
        return None
    return None


@router.post("/propose", status_code=201)
def propose_action(
    payload: ActionProposeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_mother_or_authorized_son(db, user, payload.mother_id)

    if payload.voice_session_id is not None:
        vs = db.get(VoiceSession, payload.voice_session_id)
        if vs is None or vs.mother_id != payload.mother_id:
            raise HTTPException(status_code=400, detail="Voice session does not belong to this mother.")

    if payload.idempotency_key:
        existing = db.execute(
            select(ActionExecution).where(ActionExecution.idempotency_key == payload.idempotency_key)
        ).scalar_one_or_none()
        if existing is not None:
            return _action_out(existing)

    # Validate action-specific arguments against strict allowlists
    clean_args = dict(payload.arguments)
    if payload.action_type == "music.play":
        query = str(clean_args.get("query", "")).strip()
        if not query:
            raise HTTPException(status_code=400, detail="music.play requires a non-empty 'query' argument.")
        clean_args["query"] = query[:160]
        if not clean_args.get("video_id"):
            video_id = _resolve_youtube_video_id(clean_args["query"])
            if video_id:
                clean_args["video_id"] = video_id
                clean_args["watch_url"] = f"https://www.youtube.com/watch?v={video_id}"
    elif payload.action_type == "app.open":
        target = str(clean_args.get("package_name") or clean_args.get("app") or "").strip().lower()
        if not target or target not in ALLOWED_APP_TARGETS:
            raise HTTPException(status_code=400, detail="Requested app is not in the supported safe allowlist.")
        clean_args["package_name"] = target
    elif payload.action_type == "media.volume_set":
        level = clean_args.get("level")
        direction = clean_args.get("direction")
        if level is not None:
            if not isinstance(level, (int, float)) or not (0 <= int(level) <= 100):
                raise HTTPException(status_code=400, detail="Volume level must be between 0 and 100.")
            clean_args["level"] = int(level)
        elif direction not in ("up", "down"):
            raise HTTPException(status_code=400, detail="Provide 'level' (0-100) or 'direction' ('up'/'down').")
    elif payload.action_type == "android.scroll":
        target_pkg = str(clean_args.get("foreground_app", "")).strip().lower()
        if target_pkg in FINANCIAL_BLOCKED_PACKAGES:
            raise HTTPException(
                status_code=403,
                detail="Automated scrolling inside financial or payment applications is strictly prohibited.",
            )
        direction = str(clean_args.get("direction", "down")).lower()
        if direction not in ("up", "down"):
            raise HTTPException(status_code=400, detail="Scroll direction must be 'up' or 'down'.")
        clean_args["direction"] = direction
    elif payload.action_type == "accessibility.click":
        target_pkg = str(clean_args.get("foreground_app", "")).strip().lower()
        if target_pkg in FINANCIAL_BLOCKED_PACKAGES:
            raise HTTPException(
                status_code=403,
                detail="Automated clicking inside financial or payment applications is strictly prohibited.",
            )
        target_desc = str(clean_args.get("target_description", "")).strip()
        if not target_desc:
            raise HTTPException(status_code=400, detail="accessibility.click requires 'target_description'.")
        clean_args["target_description"] = target_desc[:100]
    elif payload.action_type == "travel.open_uber":
        url = str(clean_args.get("uber_deep_link", "")).strip()
        if not url.startswith("https://m.uber.com/"):
            raise HTTPException(status_code=400, detail="travel.open_uber requires an official https://m.uber.com/ deep link.")
        clean_args["uber_deep_link"] = url

    needs_confirm = payload.action_type in CONSEQUENTIAL_ACTIONS
    now = datetime.now(UTC)

    audit = record_audit(
        db,
        actor_id=user.id,
        action=f"action.proposed.{payload.action_type}",
        resource_type="action_execution",
        resource_id=str(payload.mother_id),
        details={"confirmation_required": needs_confirm, "arguments": clean_args},
    )
    db.flush()

    action = ActionExecution(
        mother_id=payload.mother_id,
        requested_by_id=user.id,
        voice_session_id=payload.voice_session_id,
        action_type=payload.action_type,
        arguments_json=json.dumps(clean_args),
        authorization_result="confirmation_required" if needs_confirm else "authorized",
        confirmation_required=needs_confirm,
        status="awaiting_confirmation" if needs_confirm else "authorized",
        idempotency_key=payload.idempotency_key,
        audit_event_id=audit.id,
        created_at=now,
        updated_at=now,
    )
    db.add(action)
    label = (
        clean_args.get("package_name")
        or clean_args.get("query")
        or clean_args.get("destination")
        or action.action_type.replace(".", " ")
    )
    emit_activity(
        db,
        mother_id=payload.mother_id,
        voice_session_id=payload.voice_session_id,
        event_type=f"action.{action.action_type}",
        summary=f"Requested {action.action_type}: {label}",
        consent_key="activity_sharing",
        details={"action_id": str(action.id), "action_type": action.action_type, "status": action.status},
    )
    db.commit()
    db.refresh(action)
    hub.publish(
        str(payload.mother_id),
        "action.proposed",
        {"action_id": str(action.id), "action_type": action.action_type, "status": action.status},
    )
    return _action_out(action)


@router.post("/{action_id}/confirm")
def confirm_action(
    action_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    action = db.get(ActionExecution, action_id)
    if action is None:
        raise HTTPException(status_code=404, detail="Action not found.")
    if user.role != "mother" or user.id != action.mother_id:
        raise HTTPException(status_code=403, detail="Only the mother may confirm consequential device actions.")
    now = datetime.now(UTC)
    action.authorization_result = "authorized"
    action.confirmed_at = now
    action.status = "authorized"
    action.updated_at = now
    record_audit(
        db,
        actor_id=user.id,
        action=f"action.confirmed.{action.action_type}",
        resource_type="action_execution",
        resource_id=str(action.id),
    )
    db.commit()
    db.refresh(action)
    hub.publish(str(action.mother_id), "action.confirmed", {"action_id": str(action.id)})
    return _action_out(action)


@router.post("/{action_id}/status")
def report_action_status(
    action_id: uuid.UUID,
    payload: ActionStatusUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    action = db.get(ActionExecution, action_id)
    if action is None:
        raise HTTPException(status_code=404, detail="Action not found.")
    if user.role != "mother" or user.id != action.mother_id:
        raise HTTPException(status_code=403, detail="Only the mother's device may report execution status.")
    if action.confirmation_required and action.confirmed_at is None:
        raise HTTPException(status_code=409, detail="Action requires explicit confirmation before execution.")

    now = datetime.now(UTC)
    # Mark any previously playing/loading/paused music actions as stopped when a new song plays or stops
    if (action.action_type == "music.play" and payload.status == "playing") or (
        action.action_type == "music.stop" and payload.status == "stopped"
    ):
        prev_rows = db.execute(
            select(ActionExecution).where(
                ActionExecution.mother_id == action.mother_id,
                ActionExecution.id != action.id,
                ActionExecution.action_type == "music.play",
                ActionExecution.status.in_(("playing", "loading", "paused")),
            )
        ).scalars().all()
        reason = "Stopped by newer song" if payload.status == "playing" else "Stopped by voice/button"
        for prev in prev_rows:
            prev.status = "stopped"
            prev.result_detail = reason
            prev.updated_at = now

    action.status = payload.status
    action.result_detail = payload.result_detail
    action.updated_at = now

    if payload.status in ("playing", "stopped", "failed", "completed"):
        args = json.loads(action.arguments_json or "{}")
        label = args.get("query") or action.action_type.replace(".", " ")
        emit_activity(
            db,
            mother_id=action.mother_id,
            voice_session_id=action.voice_session_id,
            event_type=f"action.{payload.status}",
            summary=f"{action.action_type}: {label} ({payload.status})",
            consent_key="activity_sharing",
            details={"action_id": str(action.id), "result_detail": payload.result_detail},
        )
    record_audit(
        db,
        actor_id=user.id,
        action=f"action.status.{payload.status}",
        resource_type="action_execution",
        resource_id=str(action.id),
        details={"result_detail": payload.result_detail},
    )
    db.commit()
    db.refresh(action)
    hub.publish(
        str(action.mother_id),
        "action.status_updated",
        {"action_id": str(action.id), "action_type": action.action_type, "status": action.status},
    )
    return _action_out(action)


@router.get("/pending")
def list_pending_actions(
    mother_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role != "mother" or user.id != mother_id:
        raise HTTPException(status_code=403, detail="Only the mother's device may poll executable actions.")
    rows = db.execute(
        select(ActionExecution)
        .where(
            ActionExecution.mother_id == mother_id,
            ActionExecution.status == "authorized",
        )
        .order_by(ActionExecution.created_at.asc())
        .limit(10)
    ).scalars().all()
    return {"items": [_action_out(r) for r in rows]}


@router.get("")
def list_actions(
    mother_id: uuid.UUID,
    limit: int = Query(default=25, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = require_mother_or_authorized_son(db, user, mother_id)
    if role == "son" and not get_consent_map(db, mother_id).get("activity_sharing", True):
        return {"items": [], "sharing_enabled": False}
    rows = db.execute(
        select(ActionExecution)
        .where(ActionExecution.mother_id == mother_id)
        .order_by(desc(ActionExecution.created_at))
        .limit(limit)
    ).scalars().all()
    return {"items": [_action_out(r) for r in rows], "sharing_enabled": True}
