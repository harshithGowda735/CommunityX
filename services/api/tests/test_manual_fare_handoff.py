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
from models import Base, TravelRequest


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
    email = f"mfh-{role}-{uuid.uuid4().hex[:8]}@test.sakhie.local"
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


def _start_verified_request(client: TestClient, m_tok: str, mother_id: str):
    with patch.dict("os.environ", {"UBER_SERVER_TOKEN": ""}, clear=False):
        r = client.post(
            "/api/v1/travel/start",
            headers=_auth(m_tok),
            json={
                "mother_id": mother_id,
                "destination_query": "ISKCON Temple",
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "pickup_label": "MG Road",
            },
        )
    assert r.status_code == 201, r.text
    return r.json()


def test_manual_fare_handoff_yes_and_user_reported_outcome():
    client, _ = _make_test_client()
    try:
        m_tok, mother = _register(client, "mother", "Amma")
        son_tok, _ = _register(client, "son", "Harshith")

        # 1. Start & initiate Uber handoff with verified pickup + destination
        tr = _start_verified_request(client, m_tok, mother["id"])
        tid = tr["id"]
        assert tr["uber_deep_link"].startswith("https://m.uber.com/ul/?")
        assert tr["booking_verified_by_provider"] is False

        handed = client.post(f"/api/v1/travel/{tid}/handoff", headers=_auth(m_tok))
        assert handed.status_code == 200
        assert handed.json()["state"] == "UBER_HANDOFF_WAITING_FARE"
        assert handed.json()["handoff_count"] == 1
        assert handed.json()["uber_deep_link"].startswith("https://m.uber.com/ul/?")

        # Active endpoint surfaces the pending request for Android / Brain recovery
        active = client.get(f"/api/v1/travel/active?mother_id={mother['id']}", headers=_auth(m_tok))
        assert active.status_code == 200
        assert active.json()["active"]["id"] == tid

        # 2. Unauthorized user cannot report fare
        assert client.post(
            f"/api/v1/travel/{tid}/report-fare",
            headers=_auth(son_tok),
            json={"amount": 135, "currency": "INR"},
        ).status_code == 403

        # 3. Invalid / non-positive / non-INR fare rejected
        assert client.post(
            f"/api/v1/travel/{tid}/report-fare",
            headers=_auth(m_tok),
            json={"amount": 0, "currency": "INR"},
        ).status_code == 422
        assert client.post(
            f"/api/v1/travel/{tid}/report-fare",
            headers=_auth(m_tok),
            json={"amount": 135, "currency": "USD"},
        ).status_code == 400

        # 4. Maa returns and reports a fare -> stored with user_reported provenance, NOT booked
        rep = client.post(
            f"/api/v1/travel/{tid}/report-fare",
            headers=_auth(m_tok),
            json={"amount": 135, "currency": "INR"},
        )
        assert rep.status_code == 200
        data = rep.json()
        assert data["state"] == "AWAITING_CONFIRMATION"
        assert data["reported_fare_amount"] == 135
        assert data["currency"] == "INR"
        assert data["estimate_source"] == "user_reported"
        assert data["provider"] == "uber"
        assert data["fare_reported_at"] is not None
        assert data["confirmed_at"] is None
        assert data["booking_verified_by_provider"] is False

        # 5. Maa says YES -> explicit confirmation moves to UBER_HANDOFF_BOOKING, reopens Uber
        conf = client.post(
            f"/api/v1/travel/{tid}/confirm",
            headers=_auth(m_tok),
            json={"explicit_confirmation": True},
        )
        assert conf.status_code == 200
        assert conf.json()["state"] == "UBER_HANDOFF_BOOKING"
        assert conf.json()["handoff_count"] == 2
        assert conf.json()["confirmed_at"] is not None
        assert conf.json()["booking_verified_by_provider"] is False
        assert conf.json()["uber_deep_link"].startswith("https://m.uber.com/ul/?")

        # 6. Confirmation cannot be replayed
        replay = client.post(
            f"/api/v1/travel/{tid}/confirm",
            headers=_auth(m_tok),
            json={"explicit_confirmation": True},
        )
        assert replay.status_code == 409

        # 7. Maa reports booking completion -> USER_REPORTED_BOOKED, NOT provider-verified BOOKED
        out = client.post(
            f"/api/v1/travel/{tid}/report-outcome",
            headers=_auth(m_tok),
            json={"outcome": "booked"},
        )
        assert out.status_code == 200
        assert out.json()["state"] == "USER_REPORTED_BOOKED"
        assert out.json()["user_reported_outcome"] == "user_reported_booked"
        assert out.json()["outcome_reported_at"] is not None
        assert out.json()["booking_verified_by_provider"] is False
    finally:
        app.dependency_overrides.clear()


def test_manual_fare_handoff_no_cancels_and_expired_rejected():
    client, SessionLocal = _make_test_client()
    try:
        m_tok, mother = _register(client, "mother", "Amma")

        # NO cancels and invalidates pending confirmation
        tr = _start_verified_request(client, m_tok, mother["id"])
        tid = tr["id"]
        client.post(f"/api/v1/travel/{tid}/handoff", headers=_auth(m_tok))
        client.post(
            f"/api/v1/travel/{tid}/report-fare",
            headers=_auth(m_tok),
            json={"amount": 180, "currency": "INR"},
        )
        cancelled = client.post(f"/api/v1/travel/{tid}/cancel", headers=_auth(m_tok))
        assert cancelled.status_code == 200
        assert cancelled.json()["state"] == "CANCELLED"
        assert cancelled.json()["confirmed_at"] is None
        assert client.post(
            f"/api/v1/travel/{tid}/confirm",
            headers=_auth(m_tok),
            json={"explicit_confirmation": True},
        ).status_code == 409

        # Expired request cannot report fare or proceed
        tr2 = _start_verified_request(client, m_tok, mother["id"])
        tid2 = tr2["id"]
        client.post(f"/api/v1/travel/{tid2}/handoff", headers=_auth(m_tok))
        db = SessionLocal()
        row = db.get(TravelRequest, uuid.UUID(tid2))
        row.estimate_expires_at = datetime.now(UTC) - timedelta(minutes=1)
        db.commit()
        db.close()

        expired_rep = client.post(
            f"/api/v1/travel/{tid2}/report-fare",
            headers=_auth(m_tok),
            json={"amount": 95, "currency": "INR"},
        )
        assert expired_rep.status_code == 409
    finally:
        app.dependency_overrides.clear()


def test_manual_fare_handoff_user_reported_cancelled():
    client, _ = _make_test_client()
    try:
        m_tok, mother = _register(client, "mother", "Amma")
        tr = _start_verified_request(client, m_tok, mother["id"])
        tid = tr["id"]
        client.post(f"/api/v1/travel/{tid}/handoff", headers=_auth(m_tok))
        client.post(
            f"/api/v1/travel/{tid}/report-fare",
            headers=_auth(m_tok),
            json={"amount": 145, "currency": "INR"},
        )
        client.post(
            f"/api/v1/travel/{tid}/confirm",
            headers=_auth(m_tok),
            json={"explicit_confirmation": True},
        )
        out = client.post(
            f"/api/v1/travel/{tid}/report-outcome",
            headers=_auth(m_tok),
            json={"outcome": "cancelled"},
        )
        assert out.status_code == 200
        assert out.json()["state"] == "USER_REPORTED_CANCELLED"
        assert out.json()["user_reported_outcome"] == "user_reported_cancelled"
        assert out.json()["booking_verified_by_provider"] is False
    finally:
        app.dependency_overrides.clear()
