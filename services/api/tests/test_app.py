import os

import httpx
import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture
def client():
    return TestClient(app)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["dependencies"]["api"] == "healthy"


def test_versioned_health_checks_redis_independently(monkeypatch, client):
    class FakeRedis:
        def ping(self):
            return True

        def close(self):
            pass

    import main as main_module

    monkeypatch.setattr(main_module.redis.Redis, "from_url", lambda *args, **kwargs: FakeRedis())
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["api"] == "healthy"
    assert body["redis"] == "healthy"
    assert body["database"] in ("healthy", "unhealthy")


def test_versioned_health_reports_redis_unhealthy_on_error(monkeypatch, client):
    import main as main_module

    def fail(*args, **kwargs):
        raise ConnectionError("redis unreachable")

    monkeypatch.setattr(main_module.redis.Redis, "from_url", fail)
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["api"] == "healthy"
    assert body["redis"] == "unhealthy"


def test_start_voice_requires_credentials(monkeypatch, client):
    monkeypatch.delenv("VOQALIZE_AGENT_ID", raising=False)
    monkeypatch.delenv("VOQALIZE_SECRET_KEY", raising=False)
    response = client.post("/api/v1/voice/start", json={"init": {"user_id": "mother-1"}})
    assert response.status_code == 503
