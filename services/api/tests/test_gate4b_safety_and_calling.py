from datetime import UTC, datetime, timedelta
from unittest.mock import patch
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from db import get_db
from main import app
from models import Base, Reminder
from safety_engine import deterministic_scam_analysis, redact_sensitive_text
from telephony import is_within_quiet_hours


@compiles(PG_UUID, "sqlite")
def _compile_pg_uuid_sqlite(type_, compiler, **kw):
    return "CHAR(36)"


def _make_test_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), TestingSession


def _register(client: TestClient, role: str, name: str):
    email = f"g4b-{role}-{uuid.uuid4().hex[:8]}@test.sakhie.local"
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
    return r.json()["access_token"], r.json()["user"]


def _auth(tok: str):
    return {"Authorization": f"Bearer {tok}"}


def test_deterministic_scam_engine_matrix_and_redaction():
    # Benign
    benign = deterministic_scam_analysis("Good morning Amma, have a lovely day!")
    assert benign["risk_level"] == "low"
    assert benign["follow_up_questions"] == []

    # Suspicious APK (never claims binary scanned!)
    apk = deterministic_scam_analysis(
        "Your bank KYC expired. Download PM_KYC_Update.apk immediately or account will be blocked.",
        source_app="com.whatsapp",
        attachment_name="PM_KYC_Update.apk",
    )
    assert apk["risk_level"] == "critical"
    assert apk["risk_category"] == "suspicious_apk"
    assert "not scanned" in " ".join(apk["reasons"]).lower()
    assert apk["urgent_warning"] is not None

    # Phishing shortened URL
    url = deterministic_scam_analysis("Update your account now at https://bit.ly/fake-kyc")
    assert url["risk_level"] == "high"
    assert "shortened_url" in url["indicators"]

    # Lottery scam
    lot = deterministic_scam_analysis("Congratulations! You won a lottery jackpot prize money!")
    assert lot["risk_level"] == "high"
    assert lot["risk_category"] == "lottery_scam"

    # OTP theft + redaction
    otp = deterministic_scam_analysis("Please share OTP 482910 and account 123456789012 to verify.")
    assert otp["risk_level"] == "critical"
    assert "482910" not in otp["redacted_snippet"]
    assert "123456789012" not in otp["redacted_snippet"]
    assert redact_sensitive_text("OTP is 998877") == "OTP is [REDACTED_CODE]"


def test_safety_incident_lifecycle_followup_and_auth():
    client, _ = _make_test_client()
    try:
        m_tok, mother = _register(client, "mother", "Amma")
        son_tok, _ = _register(client, "son", "Harshith")

        # Unauthorized user cannot submit for mother
        assert client.post(
            "/api/v1/safety/analyze",
            headers=_auth(son_tok),
            json={"mother_id": mother["id"], "text": "Download update.apk"},
        ).status_code == 403

        # Mother submits simulated suspicious APK alert
        res = client.post(
            "/api/v1/safety/analyze",
            headers=_auth(m_tok),
            json={
                "mother_id": mother["id"],
                "text": "Urgent KYC update. Install SBI_KYC.apk now.",
                "source_app": "com.whatsapp",
                "attachment_name": "SBI_KYC.apk",
                "is_simulation": True,
                "use_llm_enrichment": False,
            },
        )
        assert res.status_code == 200, res.text
        inc = res.json()["incident"]
        assert inc is not None
        assert inc["is_simulation"] is True
        assert inc["evidence_provenance"] == "simulated"
        assert inc["severity"] == "critical"
        assert inc["incident_status"] == "awaiting_followup"
        inc_id = inc["id"]
        q_id = inc["follow_up_questions"][0]["id"]

        # Follow-up answer redacts numeric codes
        ans = client.post(
            f"/api/v1/safety/incidents/{inc_id}/answer",
            headers=_auth(m_tok),
            json={"question_id": q_id, "answer_text": "I don't know them, code was 654321"},
        )
        assert ans.status_code == 200
        assert "654321" not in ans.json()["follow_up_answers"][0]["answer_redacted"]

        # Mother acknowledges warning
        ack = client.post(f"/api/v1/safety/incidents/{inc_id}/acknowledge", headers=_auth(m_tok))
        assert ack.status_code == 200
        assert ack.json()["incident_status"] == "acknowledged"
        assert ack.json()["warning_acknowledged_at"] is not None
    finally:
        app.dependency_overrides.clear()


def test_financial_apps_launch_allowed_but_accessibility_blocked():
    client, _ = _make_test_client()
    try:
        m_tok, mother = _register(client, "mother", "Amma")

        # Launch PhonePe & Google Pay allowed
        for app_name in ("phonepe", "google pay"):
            ok = client.post(
                "/api/v1/actions/propose",
                headers=_auth(m_tok),
                json={"mother_id": mother["id"], "action_type": "app.open", "arguments": {"package_name": app_name}},
            )
            assert ok.status_code == 201, ok.text

        # Accessibility click/scroll inside PhonePe or GPay STRICTLY REJECTED (403)
        for pkg in ("com.phonepe.app", "com.google.android.apps.nbu.paisa.user"):
            r_click = client.post(
                "/api/v1/actions/propose",
                headers=_auth(m_tok),
                json={
                    "mother_id": mother["id"],
                    "action_type": "accessibility.click",
                    "arguments": {"target_description": "Pay", "foreground_app": pkg},
                },
            )
            assert r_click.status_code == 403
            r_scroll = client.post(
                "/api/v1/actions/propose",
                headers=_auth(m_tok),
                json={
                    "mother_id": mother["id"],
                    "action_type": "android.scroll",
                    "arguments": {"direction": "down", "foreground_app": pkg},
                },
            )
            assert r_scroll.status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_calling_foundation_consent_quiet_hours_and_webhook_idempotency():
    client, SessionLocal = _make_test_client()
    try:
        m_tok, mother = _register(client, "mother", "Amma")
        son_tok, son = _register(client, "son", "Harshith")

        # Pair mother & son
        pair_req = client.post(
            "/api/v1/families/request",
            headers=_auth(son_tok),
            json={"mother_email": mother["email"]},
        )
        assert pair_req.status_code == 201, pair_req.text
        rel_id = pair_req.json()["id"]
        assert client.post(f"/api/v1/families/{rel_id}/accept", headers=_auth(m_tok)).status_code == 200

        # Create a reminder directly for mother
        db = SessionLocal()
        rem = Reminder(
            mother_id=uuid.UUID(mother["id"]),
            created_by_id=uuid.UUID(son["id"]),
            title="Evening tablet",
            category="medication",
            scheduled_at=datetime.now(UTC) + timedelta(minutes=10),
            timezone="Asia/Kolkata",
            status="scheduled",
        )
        db.add(rem)
        db.commit()
        rem_id = str(rem.id)
        db.close()

        # Quiet hours helper sanity check
        assert is_within_quiet_hours(datetime(2026, 12, 31, 18, 0, tzinfo=UTC), "Asia/Kolkata", "21:30", "07:30") is True  # 23:30 IST
        assert is_within_quiet_hours(datetime(2026, 12, 31, 6, 0, tzinfo=UTC), "Asia/Kolkata", "21:30", "07:30") is False  # 11:30 IST

        # Blocked without calling consent
        blocked = client.post(
            "/api/v1/calling/escalate",
            headers=_auth(m_tok),
            json={"reminder_id": rem_id, "idempotency_key": "call-k1", "simulate": True},
        )
        assert blocked.status_code == 201
        assert blocked.json()["status"] == "blocked_policy"

        # Mother grants calling consent; we bypass quiet hours by setting 03:00-03:01
        assert client.put(
            f"/api/v1/calling/policy?mother_id={mother['id']}",
            headers=_auth(m_tok),
            json={"calling_consent": True, "opted_out": False},
        ).status_code == 200

        with patch("calling_router.is_within_quiet_hours", return_value=False):
            # Force policy enabled in DB as authorized caregiver
            db = SessionLocal()
            from models import ReminderEscalationPolicy
            pol = db.query(ReminderEscalationPolicy).filter_by(mother_id=uuid.UUID(mother["id"])).first()
            pol.enabled = True
            pol.max_attempts = 1
            db.commit()
            db.close()

            # Simulated call starts
            started = client.post(
                "/api/v1/calling/escalate",
                headers=_auth(m_tok),
                json={"reminder_id": rem_id, "idempotency_key": "call-k2", "simulate": True},
            )
            assert started.status_code == 201
            assert started.json()["is_simulation"] is True
            assert started.json()["status"] == "dialing"
            pcid = started.json()["provider_call_id"]

            # Retry limit reached on second call
            limited = client.post(
                "/api/v1/calling/escalate",
                headers=_auth(m_tok),
                json={"reminder_id": rem_id, "idempotency_key": "call-k3", "simulate": True},
            )
            assert limited.json()["status"] == "blocked_policy"

        # Answering call does NOT acknowledge reminder
        wh1 = client.post("/api/v1/calling/webhooks/status", json={"provider_call_id": pcid, "status": "answered"})
        assert wh1.status_code == 200
        db = SessionLocal()
        assert db.get(Reminder, uuid.UUID(rem_id)).status == "scheduled"
        db.close()

        # Duplicate webhook returns duplicate=True
        wh_dup = client.post("/api/v1/calling/webhooks/status", json={"provider_call_id": pcid, "status": "answered"})
        assert wh_dup.json()["duplicate"] is True

        # Explicit "done" response acknowledges reminder
        wh_done = client.post(
            "/api/v1/calling/webhooks/status",
            json={"provider_call_id": pcid, "status": "completed", "mother_response": "done"},
        )
        assert wh_done.status_code == 200
        db = SessionLocal()
        assert db.get(Reminder, uuid.UUID(rem_id)).status == "acknowledged"
        db.close()
    finally:
        app.dependency_overrides.clear()
