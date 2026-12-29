import os
import uuid
from datetime import UTC, datetime, timedelta

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://sakhie:sakhie@127.0.0.1:5433/sakhie")

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _register(role: str, name: str):
    email = f"{role}-{uuid.uuid4().hex[:10]}@test.sakhie.local"
    r = client.post(
        "/api/v1/auth/register",
        json={
            "display_name": name,
            "email": email,
            "password": "StrongPassword123!",
            "role": role,
            "timezone": "Asia/Kolkata",
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    return body["access_token"], body["user"], email


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_full_gate2_lifecycle_and_authorization():
    # 1. Register mother, authorized son, and unrelated son
    mother_tok, mother, mother_email = _register("mother", "Amma")
    son_tok, son, _ = _register("son", "Arjun")
    stranger_tok, stranger, _ = _register("son", "Stranger")

    # 2. Before pairing accepted, son cannot create reminders or read dashboard
    scheduled_iso = (datetime.now(UTC) - timedelta(minutes=5)).isoformat()
    r = client.post(
        "/api/v1/reminders",
        headers=_auth(son_tok),
        json={
            "mother_id": mother["id"],
            "title": "Water reminder",
            "category": "water",
            "scheduled_at": scheduled_iso,
            "timezone": "Asia/Kolkata",
            "recurrence_rule": "daily",
        },
    )
    assert r.status_code == 403

    # 3. Request pairing & accept pairing
    pair_req = client.post(
        "/api/v1/families/request",
        headers=_auth(son_tok),
        json={"mother_email": mother_email},
    )
    assert pair_req.status_code == 201, pair_req.text
    rel_id = pair_req.json()["id"]
    assert pair_req.json()["status"] == "pending"

    # Son cannot self-accept pairing
    assert client.post(f"/api/v1/families/{rel_id}/accept", headers=_auth(son_tok)).status_code == 403

    accept = client.post(f"/api/v1/families/{rel_id}/accept", headers=_auth(mother_tok))
    assert accept.status_code == 200
    assert accept.json()["status"] == "accepted"

    # 4. Son creates reminder
    created = client.post(
        "/api/v1/reminders",
        headers=_auth(son_tok),
        json={
            "mother_id": mother["id"],
            "title": "Afternoon water",
            "description": "Please drink one glass of warm water.",
            "category": "water",
            "scheduled_at": scheduled_iso,
            "timezone": "Asia/Kolkata",
            "recurrence_rule": "daily",
        },
    )
    assert created.status_code == 201, created.text
    rem = created.json()
    rem_id = rem["id"]
    assert rem["status"] == "scheduled"

    # 5. Mother CANNOT create, edit, pause, or cancel reminders
    assert client.post(
        "/api/v1/reminders",
        headers=_auth(mother_tok),
        json={
            "mother_id": mother["id"],
            "title": "Unauthorized",
            "category": "custom",
            "scheduled_at": scheduled_iso,
            "timezone": "Asia/Kolkata",
        },
    ).status_code == 403
    assert client.patch(f"/api/v1/reminders/{rem_id}", headers=_auth(mother_tok), json={"title": "Hacked"}).status_code == 403
    assert client.post(f"/api/v1/reminders/{rem_id}/pause", headers=_auth(mother_tok)).status_code == 403
    assert client.post(f"/api/v1/reminders/{rem_id}/cancel", headers=_auth(mother_tok)).status_code == 403

    # 6. Unrelated son CANNOT access records
    assert client.get(f"/api/v1/reminders?mother_id={mother['id']}", headers=_auth(stranger_tok)).status_code == 403
    assert client.get(f"/api/v1/dashboard/summary?mother_id={mother['id']}", headers=_auth(stranger_tok)).status_code == 403
    assert client.get(f"/api/v1/activity?mother_id={mother['id']}", headers=_auth(stranger_tok)).status_code == 403
    assert client.get(f"/api/v1/conversations?mother_id={mother['id']}", headers=_auth(stranger_tok)).status_code == 403
    assert client.get(f"/api/v1/safety/alerts?mother_id={mother['id']}", headers=_auth(stranger_tok)).status_code == 403

    # 7. Son edits, pauses, resumes reminder
    upd = client.patch(
        f"/api/v1/reminders/{rem_id}",
        headers=_auth(son_tok),
        json={"title": "Afternoon warm water"},
    )
    assert upd.status_code == 200
    assert upd.json()["title"] == "Afternoon warm water"

    paused = client.post(f"/api/v1/reminders/{rem_id}/pause", headers=_auth(son_tok))
    assert paused.status_code == 200
    assert paused.json()["status"] == "paused"

    resumed = client.post(f"/api/v1/reminders/{rem_id}/resume", headers=_auth(son_tok))
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "scheduled"

    # 8. Due reminders includes it; delivery does NOT mark it acknowledged
    due = client.get(f"/api/v1/reminders/due?mother_id={mother['id']}", headers=_auth(mother_tok))
    assert due.status_code == 200
    assert any(item["id"] == rem_id for item in due.json())

    delivered = client.post(
        f"/api/v1/reminders/{rem_id}/events",
        headers=_auth(mother_tok),
        json={"event_type": "reminder.delivered", "idempotency_key": f"del-{rem_id}"},
    )
    assert delivered.status_code == 200
    assert delivered.json()["status"] == "delivered"
    assert delivered.json()["delivery_attempts"] == 1

    # Duplicate delivery event is idempotent
    delivered_dup = client.post(
        f"/api/v1/reminders/{rem_id}/events",
        headers=_auth(mother_tok),
        json={"event_type": "reminder.delivered", "idempotency_key": f"del-{rem_id}"},
    )
    assert delivered_dup.status_code == 200
    assert delivered_dup.json()["delivery_attempts"] == 1

    # 9. Not-completed remains distinct
    not_done = client.post(
        f"/api/v1/reminders/{rem_id}/events",
        headers=_auth(mother_tok),
        json={"event_type": "reminder.not_completed", "note": "Will drink shortly"},
    )
    assert not_done.status_code == 200
    assert not_done.json()["status"] == "not_completed"

    # 10. Explicit acknowledgement with idempotency
    ack_key = f"ack-{rem_id}"
    ack = client.post(
        f"/api/v1/reminders/{rem_id}/events",
        headers=_auth(mother_tok),
        json={"event_type": "reminder.acknowledged", "idempotency_key": ack_key},
    )
    assert ack.status_code == 200
    assert ack.json()["status"] == "acknowledged"
    event_count_after_ack = len(ack.json()["events"])

    ack_dup = client.post(
        f"/api/v1/reminders/{rem_id}/events",
        headers=_auth(mother_tok),
        json={"event_type": "reminder.acknowledged", "idempotency_key": ack_key},
    )
    assert ack_dup.status_code == 200
    assert len(ack_dup.json()["events"]) == event_count_after_ack

    # 11. Consent enforcement for conversation transcripts
    turn = client.post(
        "/api/v1/conversations/turns",
        headers=_auth(mother_tok),
        json={"speaker": "mother", "text": "Private family chat", "language": "en-IN"},
    )
    assert turn.status_code == 201

    # Default conversation_transcript_sharing is False -> son sees restricted
    conv_hidden = client.get(f"/api/v1/conversations?mother_id={mother['id']}", headers=_auth(son_tok))
    assert conv_hidden.status_code == 200
    assert conv_hidden.json()["transcript_sharing_enabled"] is False
    assert conv_hidden.json()["items"][0]["turns"][0]["text"] is None
    assert conv_hidden.json()["items"][0]["turns"][0]["transcript_restricted"] is True

    # Son CANNOT override mother's consent
    assert client.put(
        f"/api/v1/mothers/{mother['id']}/consent",
        headers=_auth(son_tok),
        json={"conversation_transcript_sharing": True},
    ).status_code == 403

    # Mother enables transcript sharing -> son can now see it
    consent_up = client.put(
        f"/api/v1/mothers/{mother['id']}/consent",
        headers=_auth(mother_tok),
        json={"conversation_transcript_sharing": True},
    )
    assert consent_up.status_code == 200
    conv_visible = client.get(f"/api/v1/conversations?mother_id={mother['id']}", headers=_auth(son_tok))
    assert conv_visible.status_code == 200
    assert conv_visible.json()["items"][0]["turns"][0]["text"] == "Private family chat"

    # 12. Safety alert simulation + resolve
    alert = client.post(
        "/api/v1/safety/alerts",
        headers=_auth(mother_tok),
        json={
            "mother_id": mother["id"],
            "alert_type": "otp_social_engineering",
            "severity": "high",
            "title": "Simulated OTP scam warning",
            "detected_summary": "Caller asked for a bank OTP during demo scenario.",
            "action_taken": "Sakhie warned mother never to share OTPs.",
            "follow_up_needed": True,
            "is_simulation": True,
        },
    )
    assert alert.status_code == 201
    alert_id = alert.json()["id"]
    assert alert.json()["is_simulation"] is True

    resolved = client.post(f"/api/v1/safety/alerts/{alert_id}/resolve", headers=_auth(son_tok))
    assert resolved.status_code == 200
    assert resolved.json()["resolved_at"] is not None

    # 13. Dashboard summary reflects real data
    summary = client.get(f"/api/v1/dashboard/summary?mother_id={mother['id']}", headers=_auth(son_tok))
    assert summary.status_code == 200
    s_body = summary.json()
    assert s_body["reminders"]["completed"] == 1
    assert s_body["recent_conversations_count"] == 1

    # 14. Audit events recorded
    audits = client.get(f"/api/v1/audit-events?mother_id={mother['id']}", headers=_auth(son_tok))
    assert audits.status_code == 200
    actions = {a["action"] for a in audits.json()}
    assert "reminder.created" in actions
    assert "reminder.acknowledged" in actions
    assert "consent.updated" in actions
    assert "safety.alert_created" in actions

    # 15. Cancel reminder (son)
    cancelled = client.post(f"/api/v1/reminders/{rem_id}/cancel", headers=_auth(son_tok))
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"


def test_daughter_qr_pairing_and_profile_update():
    # Register daughter account
    d_tok, daughter, _ = _register("daughter", "Ananya")

    # Generate one-time QR pairing code
    qr = client.post(
        "/api/v1/families/pairing-code",
        headers=_auth(d_tok),
        json={"mother_display_name": "Amma"},
    )
    assert qr.status_code == 201, qr.text
    code = qr.json()["pairing_code"]
    assert qr.json()["caregiver_name"] == "Ananya"
    assert qr.json()["caregiver_role"] == "daughter"

    # Mother scans QR with zero email/password
    paired = client.post("/api/v1/families/pair-by-qr", json={"pairing_code": code})
    assert paired.status_code == 201, paired.text
    body = paired.json()
    mother_id = body["mother"]["id"]
    mother_tok = body["access_token"]
    assert body["caregiver"]["display_name"] == "Ananya"

    # Single-use replay is rejected
    replay = client.post("/api/v1/families/pair-by-qr", json={"pairing_code": code})
    assert replay.status_code == 400

    # Rename daughter and verify caregiver endpoint reflects new name for voice calls
    upd = client.patch(
        "/api/v1/auth/me",
        headers=_auth(d_tok),
        json={"display_name": "Kavya", "role": "daughter"},
    )
    assert upd.status_code == 200
    assert upd.json()["display_name"] == "Kavya"

    cg = client.get(f"/api/v1/mothers/{mother_id}/caregiver", headers=_auth(mother_tok))
    assert cg.status_code == 200
    assert cg.json()["caregiver"]["display_name"] == "Kavya"

    # Daughter can create reminders for the QR-paired mother
    rem = client.post(
        "/api/v1/reminders",
        headers=_auth(d_tok),
        json={
            "mother_id": mother_id,
            "title": "Evening tea",
            "category": "food",
            "scheduled_at": datetime.now(UTC).isoformat(),
            "timezone": "Asia/Kolkata",
        },
    )
    assert rem.status_code == 201, rem.text

