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


def test_start_voice_requires_credentials(monkeypatch, client):
    monkeypatch.delenv("VOQALIZE_AGENT_ID", raising=False)
    monkeypatch.delenv("VOQALIZE_SECRET_KEY", raising=False)
    response = client.post("/api/v1/voice/start", json={"init": {"user_id": "mother-1"}})
    assert response.status_code == 503
