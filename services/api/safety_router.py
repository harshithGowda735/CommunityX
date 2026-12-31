import json
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from db import get_db
from events import hub
from models import SafetyAlert, User
from safety_engine import (
    deterministic_scam_analysis,
    enrich_scam_analysis_with_groq,
    redact_sensitive_text,
)
from security import (
    emit_activity,
    get_consent_map,
    get_current_user,
    record_audit,
    require_mother_or_authorized_son,
)

router = APIRouter(prefix="/api/v1/safety", tags=["safety"])


def _utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def _incident_out(a: SafetyAlert, *, include_answers: bool = True) -> dict[str, Any]:
    try:
        indicators = json.loads(a.indicators_json) if a.indicators_json else []
    except Exception:
        indicators = []
    try:
        questions = json.loads(a.follow_up_questions_json) if a.follow_up_questions_json else []
    except Exception:
        questions = []
    try:
        answers = json.loads(a.follow_up_answers_json) if (include_answers and a.follow_up_answers_json) else []
    except Exception:
        answers = []
    return {
        "id": str(a.id),
        "mother_id": str(a.mother_id),
        "alert_type": a.alert_type,
        "severity": a.severity,
        "risk_category": a.risk_category,
        "title": a.title,
        "detected_summary": a.detected_summary,
        "action_taken": a.action_taken,
        "recommended_action": a.recommended_action or a.action_taken,
        "indicators": indicators,
        "evidence_provenance": a.evidence_provenance or "notification_text",
        "detection_confidence": a.detection_confidence or "medium",
        "source_app": a.source_app,
        "redacted_snippet": a.redacted_snippet,
        "follow_up_questions": questions,
        "follow_up_answers": answers,
        "incident_status": a.incident_status or ("resolved" if a.resolved_at else "open"),
        "follow_up_needed": bool(a.follow_up_needed),
        "is_simulation": bool(a.is_simulation),
        "warning_acknowledged_at": _utc(a.warning_acknowledged_at).isoformat() if a.warning_acknowledged_at else None,
        "resolved_at": _utc(a.resolved_at).isoformat() if a.resolved_at else None,
        "created_at": (_utc(a.created_at) or datetime.now(UTC)).isoformat(),
    }


class SafetyAnalyzeRequest(BaseModel):
    mother_id: uuid.UUID
    text: str = Field(default="", max_length=2000)
    sender: str | None = Field(default=None, max_length=160)
    source_app: str | None = Field(default=None, max_length=80)
    attachment_name: str | None = Field(default=None, max_length=240)
    is_simulation: bool = False
    use_llm_enrichment: bool = True


class FollowUpAnswerRequest(BaseModel):
    question_id: str = Field(..., min_length=1, max_length=64)
    answer_text: str = Field(..., min_length=1, max_length=500)


@router.post("/analyze")
async def analyze_safety_message(
    payload: SafetyAnalyzeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role != "mother" or user.id != payload.mother_id:
        raise HTTPException(status_code=403, detail="Only the mother's device or authorized Brain may submit messages for safety analysis.")

    result = deterministic_scam_analysis(
        payload.text,
        sender=payload.sender,
        source_app=payload.source_app,
        attachment_name=payload.attachment_name,
    )
    if payload.use_llm_enrichment and result["risk_level"] != "low":
        result = await enrich_scam_analysis_with_groq(result)

    if payload.is_simulation:
        result["evidence_provenance"] = "simulated"

    created_incident: dict[str, Any] | None = None
    # Create SafetyAlert incident only when risk warrants it (medium, high, critical)
    if result["risk_level"] in ("medium", "high", "critical"):
        now = datetime.now(UTC)
        alert_type = (
            "otp_social_engineering"
            if result["risk_category"] == "otp_social_engineering"
            else "scam_warning"
        )
        title_map = {
            "suspicious_apk": "Suspicious APK file warning",
            "otp_social_engineering": "OTP / PIN sharing scam warning",
            "bank_kyc_scam": "Fake bank KYC threat detected",
            "phishing_url": "Suspicious link detected",
            "lottery_scam": "Lottery or prize scam detected",
            "refund_scam": "Refund / UPI lure detected",
            "impersonation": "Possible impersonation warning",
        }
        title = title_map.get(result["risk_category"], "Suspicious message detected")
        if payload.is_simulation:
            title = f"[Simulation] {title}"
        alert = SafetyAlert(
            mother_id=payload.mother_id,
            alert_type=alert_type,
            severity=result["risk_level"],
            title=title,
            detected_summary=" ".join(result["reasons"]) or "Suspicious indicators detected.",
            action_taken=result["recommended_action"],
            recommended_action=result["recommended_action"],
            follow_up_needed=True,
            is_simulation=payload.is_simulation,
            source_app=payload.source_app,
            evidence_provenance=result["evidence_provenance"],
            risk_category=result["risk_category"],
            indicators_json=json.dumps(result["indicators"]),
            detection_confidence=result["detection_confidence"],
            follow_up_questions_json=json.dumps(result["follow_up_questions"]),
            follow_up_answers_json=json.dumps([]),
            incident_status="awaiting_followup",
            redacted_snippet=result["redacted_snippet"],
            created_at=now,
        )
        db.add(alert)
        db.flush()
        record_audit(
            db,
            actor_id=user.id,
            action="safety.incident_created",
            resource_type="safety_alert",
            resource_id=str(alert.id),
            details={
                "severity": alert.severity,
                "category": alert.risk_category,
                "source_app": alert.source_app,
                "is_simulation": alert.is_simulation,
            },
        )
        emit_activity(
            db,
            mother_id=payload.mother_id,
            event_type="safety.alert_created",
            summary=f"{title} ({alert.severity})",
            consent_key="safety_alert_sharing",
        )
        db.commit()
        db.refresh(alert)
        created_incident = _incident_out(alert)
        hub.publish(
            str(payload.mother_id),
            "safety.alert_created",
            {
                "incident_id": str(alert.id),
                "severity": alert.severity,
                "risk_category": alert.risk_category,
                "is_simulation": alert.is_simulation,
            },
        )

    return {
        "analysis": result,
        "incident": created_incident,
    }


@router.get("/incidents/active")
def get_active_incident(
    mother_id: uuid.UUID = Query(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = require_mother_or_authorized_son(db, user, mother_id)
    consent = get_consent_map(db, mother_id)
    if role != "mother" and not consent.get("safety_alert_sharing", True):
        return {"active": None, "consent_restricted": True}

    row = db.execute(
        select(SafetyAlert)
        .where(
            SafetyAlert.mother_id == mother_id,
            SafetyAlert.resolved_at.is_(None),
        )
        .order_by(desc(SafetyAlert.created_at))
    ).scalars().first()
    return {
        "active": _incident_out(
            row,
            include_answers=(role == "mother" or consent.get("safety_alert_sharing", True)),
        )
        if row
        else None,
        "consent_restricted": False,
    }


@router.get("/incidents")
def list_safety_incidents(
    mother_id: uuid.UUID = Query(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = require_mother_or_authorized_son(db, user, mother_id)
    consent = get_consent_map(db, mother_id)
    if role != "mother" and not consent.get("safety_alert_sharing", True):
        return {"items": [], "consent_restricted": True}

    rows = db.execute(
        select(SafetyAlert)
        .where(SafetyAlert.mother_id == mother_id)
        .order_by(desc(SafetyAlert.created_at))
        .limit(50)
    ).scalars().all()
    return {"items": [_incident_out(r) for r in rows], "consent_restricted": False}


@router.get("/incidents/{incident_id}")
def get_safety_incident(
    incident_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alert = db.get(SafetyAlert, incident_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    role = require_mother_or_authorized_son(db, user, alert.mother_id)
    consent = get_consent_map(db, alert.mother_id)
    if role != "mother" and not consent.get("safety_alert_sharing", True):
        raise HTTPException(status_code=403, detail="Mother has disabled safety alert sharing.")
    return _incident_out(alert)


@router.post("/incidents/{incident_id}/answer")
def record_followup_answer(
    incident_id: uuid.UUID,
    payload: FollowUpAnswerRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alert = db.get(SafetyAlert, incident_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if user.role != "mother" or user.id != alert.mother_id:
        raise HTTPException(status_code=403, detail="Only the mother may record follow-up answers.")

    questions = json.loads(alert.follow_up_questions_json) if alert.follow_up_questions_json else []
    answers = json.loads(alert.follow_up_answers_json) if alert.follow_up_answers_json else []
    now = datetime.now(UTC).isoformat()

    # Always redact numeric OTP/PIN-like digits before persistence
    redacted_answer = redact_sensitive_text(payload.answer_text)
    for q in questions:
        if q.get("id") == payload.question_id:
            q["asked"] = True
            q["answered"] = True

    answers.append({
        "question_id": payload.question_id,
        "answer_redacted": redacted_answer,
        "answered_at": now,
    })

    alert.follow_up_questions_json = json.dumps(questions)
    alert.follow_up_answers_json = json.dumps(answers)
    all_answered = bool(questions) and all(q.get("answered") for q in questions)
    alert.incident_status = "advice_delivered" if all_answered else "awaiting_followup"

    # Escalate severity if mother says she opened/downloaded/shared
    ans_low = redacted_answer.lower()
    if any(w in ans_low for w in ("downloaded", "installed", "opened it", "shared", "entered pin", "clicked")):
        if alert.severity in ("medium", "high"):
            alert.severity = "critical"
        alert.follow_up_needed = True

    record_audit(
        db,
        actor_id=user.id,
        action="safety.followup_answered",
        resource_type="safety_alert",
        resource_id=str(alert.id),
        details={"question_id": payload.question_id, "severity": alert.severity},
    )
    db.commit()
    db.refresh(alert)
    hub.publish(
        str(alert.mother_id),
        "safety.incident_updated",
        {"incident_id": str(alert.id), "incident_status": alert.incident_status, "severity": alert.severity},
    )
    return _incident_out(alert)


@router.post("/incidents/{incident_id}/acknowledge")
def acknowledge_warning(
    incident_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alert = db.get(SafetyAlert, incident_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    if user.role != "mother" or user.id != alert.mother_id:
        raise HTTPException(status_code=403, detail="Only the mother may acknowledge a safety warning.")
    alert.warning_acknowledged_at = datetime.now(UTC)
    alert.incident_status = "acknowledged"
    record_audit(db, actor_id=user.id, action="safety.warning_acknowledged", resource_type="safety_alert", resource_id=str(alert.id))
    db.commit()
    db.refresh(alert)
    hub.publish(str(alert.mother_id), "safety.incident_updated", {"incident_id": str(alert.id), "incident_status": "acknowledged"})
    return _incident_out(alert)


@router.post("/incidents/{incident_id}/resolve")
def resolve_incident(
    incident_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alert = db.get(SafetyAlert, incident_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Safety incident not found.")
    require_mother_or_authorized_son(db, user, alert.mother_id)
    alert.resolved_at = datetime.now(UTC)
    alert.follow_up_needed = False
    alert.incident_status = "resolved"
    record_audit(db, actor_id=user.id, action="safety.incident_resolved", resource_type="safety_alert", resource_id=str(alert.id))
    db.commit()
    db.refresh(alert)
    hub.publish(str(alert.mother_id), "safety.incident_resolved", {"incident_id": str(alert.id)})
    return _incident_out(alert)
