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
    email = f"tr-{role}-{uuid.uuid4().hex[:8]}@test.sakhie.local"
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


def test_temple_travel_state_machine_full_matrix():
    client, SessionLocal = _make_test_client()
    try:
        m_tok, mother = _register(client, "mother", "Amma")
        son_tok, _ = _register(client, "son", "Harshith")

        # 1. Missing / ambiguous destination -> DESTINATION_REQUIRED
        r1 = client.post(
            "/api/v1/travel/start",
            headers=_auth(m_tok),
            json={"mother_id": mother["id"], "destination_query": "temple"},
        )
        assert r1.status_code == 201
        assert r1.json()["state"] == "DESTINATION_REQUIRED"

        # 2. Valid destination without location -> LOCATION_RESOLUTION
        r2 = client.post(
            "/api/v1/travel/start",
            headers=_auth(m_tok),
            json={"mother_id": mother["id"], "destination_query": "ISKCON"},
        )
        assert r2.status_code == 201
        assert r2.json()["state"] == "LOCATION_RESOLUTION"
        assert "ISKCON" in r2.json()["destination_name"]
        assert r2.json()["uber_deep_link"].startswith("https://m.uber.com/ul/?")

        # 3. Estimate unavailable (no UBER_SERVER_TOKEN) -> honest deep_link_only, NO fake fare
        with patch.dict("os.environ", {"UBER_SERVER_TOKEN": ""}, clear=False):
            r3 = client.post(
                "/api/v1/travel/start",
                headers=_auth(m_tok),
                json={
                    "mother_id": mother["id"],
                    "destination_query": "ISKCON",
                    "pickup_lat": 12.9716,
                    "pickup_lng": 77.5946,
                    "pickup_label": "MG Road",
                    "idempotency_key": "idem-tr-1",
                },
            )
        assert r3.status_code == 201
        assert r3.json()["state"] == "AWAITING_CONFIRMATION"
        assert r3.json()["fare_estimate_text"] is None
        assert r3.json()["estimate_source"] == "deep_link_only"
        tid = r3.json()["id"]

        # 4. Duplicate booking prevention (idempotency_key returns same request)
        r3_dup = client.post(
            "/api/v1/travel/start",
            headers=_auth(m_tok),
            json={
                "mother_id": mother["id"],
                "destination_query": "ISKCON",
                "pickup_lat": 12.9716,
                "pickup_lng": 77.5946,
                "idempotency_key": "idem-tr-1",
            },
        )
        assert r3_dup.json()["id"] == tid

        # 5. Unauthorized booking attempt by son -> 403
        assert client.post(
            f"/api/v1/travel/{tid}/confirm",
            headers=_auth(son_tok),
            json={"explicit_confirmation": True},
        ).status_code == 403

        # 6. Ambiguous / missing explicit confirmation -> 400
        assert client.post(
            f"/api/v1/travel/{tid}/confirm",
            headers=_auth(m_tok),
            json={"explicit_confirmation": False},
        ).status_code == 400

        # 7. Cancel during pending confirmation -> CANCELLED
        cancelled = client.post(f"/api/v1/travel/{tid}/cancel", headers=_auth(m_tok))
        assert cancelled.status_code == 200
        assert cancelled.json()["state"] == "CANCELLED"
        assert client.post(
            f"/api/v1/travel/{tid}/confirm",
            headers=_auth(m_tok),
            json={"explicit_confirmation": True},
        ).status_code == 409

        # 8. Estimate available via mocked Uber API -> confirm -> booked / failed
        with patch("travel_router.fetch_uber_auto_estimate") as mock_est:
            mock_est.return_value = {
                "available": True,
                "source": "uber_api",
                "vehicle_category": "Uber Auto",
                "estimate": "₹120-150",
                "currency": "INR",
            }
            r4 = client.post(
                "/api/v1/travel/start",
                headers=_auth(m_tok),
                json={
                    "mother_id": mother["id"],
                    "destination_query": "ISKCON Temple",
                    "pickup_lat": 12.9716,
                    "pickup_lng": 77.5946,
                    "pickup_label": "Home",
                },
            )
        assert r4.status_code == 201
        assert r4.json()["fare_estimate_text"] == "₹120-150"
        assert r4.json()["estimate_source"] == "uber_api"
        tid2 = r4.json()["id"]

        # Expired estimate -> 409
        db = SessionLocal()
        row = db.get(TravelRequest, uuid.UUID(tid2))
        row.estimate_expires_at = datetime.now(UTC) - timedelta(minutes=1)
        db.commit()
        db.close()
        assert client.post(
            f"/api/v1/travel/{tid2}/confirm",
            headers=_auth(m_tok),
            json={"explicit_confirmation": True},
        ).status_code == 409

        # Fresh estimate -> confirm -> booking failure
        with patch("travel_router.fetch_uber_auto_estimate") as mock_est:
            mock_est.return_value = {
                "available": True,
                "source": "uber_api",
                "vehicle_category": "Uber Auto",
                "estimate": "₹110-130",
                "currency": "INR",
            }
            r5 = client.post(
                "/api/v1/travel/start",
                headers=_auth(m_tok),
                json={
                    "mother_id": mother["id"],
                    "destination_query": "Bull Temple",
                    "pickup_lat": 12.9716,
                    "pickup_lng": 77.5946,
                },
            )
        tid3 = r5.json()["id"]
        conf = client.post(
            f"/api/v1/travel/{tid3}/confirm",
            headers=_auth(m_tok),
            json={"explicit_confirmation": True},
        )
        assert conf.status_code == 200
        assert conf.json()["state"] == "BOOKING"

        failed = client.post(
            f"/api/v1/travel/{tid3}/result",
            headers=_auth(m_tok),
            json={"status": "failed", "failure_reason": "No drivers nearby"},
        )
        assert failed.status_code == 200
        assert failed.json()["state"] == "FAILED"
    finally:
        app.dependency_overrides.clear()
