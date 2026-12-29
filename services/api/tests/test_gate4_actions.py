import os
import uuid

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://sakhie:sakhie@127.0.0.1:5433/sakhie")

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _register(role: str, name: str):
    email = f"g4-{role}-{uuid.uuid4().hex[:8]}@test.sakhie.local"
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
    return r.json()["access_token"], r.json()["user"], email


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_action_execution_authorization_confirmation_and_idempotency():
    son_tok, son, _ = _register("son", "Harshith")
    stranger_tok, _, _ = _register("son", "Stranger")
    m_tok, mother, m_email = _register("mother", "Amma")

    rel = client.post("/api/v1/families/request", headers=_auth(son_tok), json={"mother_email": m_email}).json()
    client.post(f"/api/v1/families/{rel['id']}/accept", headers=_auth(m_tok))

    # 1. Propose music.play -> authorized immediately (non-consequential)
    idem = f"play-{uuid.uuid4().hex[:8]}"
    play = client.post(
        "/api/v1/actions/propose",
        headers=_auth(m_tok),
        json={
            "mother_id": mother["id"],
            "action_type": "music.play",
            "arguments": {"query": "Hanuman bhajan", "category": "devotional"},
            "idempotency_key": idem,
        },
    )
    assert play.status_code == 201, play.text
    aid = play.json()["id"]
    assert play.json()["status"] == "authorized"
    assert play.json()["confirmation_required"] is False

    # Replay with same idempotency_key returns same record
    replay = client.post(
        "/api/v1/actions/propose",
        headers=_auth(m_tok),
        json={
            "mother_id": mother["id"],
            "action_type": "music.play",
            "arguments": {"query": "Hanuman bhajan"},
            "idempotency_key": idem,
        },
    )
    assert replay.json()["id"] == aid

    # Empty query rejected
    assert client.post(
        "/api/v1/actions/propose",
        headers=_auth(m_tok),
        json={"mother_id": mother["id"], "action_type": "music.play", "arguments": {"query": ""}},
    ).status_code == 400

    # Unauthorized cross-family denied
    assert client.get(f"/api/v1/actions?mother_id={mother['id']}", headers=_auth(stranger_tok)).status_code == 403
    assert client.post(
        f"/api/v1/actions/{aid}/status",
        headers=_auth(stranger_tok),
        json={"status": "playing"},
    ).status_code == 403

    # Only mother's device may report execution status (not son)
    assert client.post(
        f"/api/v1/actions/{aid}/status",
        headers=_auth(son_tok),
        json={"status": "playing"},
    ).status_code == 403

    # Mother's device confirms playback started -> now visible to son
    playing = client.post(
        f"/api/v1/actions/{aid}/status",
        headers=_auth(m_tok),
        json={"status": "playing", "result_detail": "Media intent launched on iQOO"},
    )
    assert playing.status_code == 200
    assert playing.json()["status"] == "playing"

    son_list = client.get(f"/api/v1/actions?mother_id={mother['id']}", headers=_auth(son_tok))
    assert son_list.status_code == 200
    assert son_list.json()["items"][0]["status"] == "playing"

    # 2. Consequential action family.call_request requires explicit confirmation
    call_req = client.post(
        "/api/v1/actions/propose",
        headers=_auth(m_tok),
        json={
            "mother_id": mother["id"],
            "action_type": "family.call_request",
            "arguments": {"target": "Harshith"},
        },
    )
    assert call_req.status_code == 201
    cid = call_req.json()["id"]
    assert call_req.json()["confirmation_required"] is True
    assert call_req.json()["status"] == "awaiting_confirmation"

    # Cannot execute before confirmation
    assert client.post(
        f"/api/v1/actions/{cid}/status",
        headers=_auth(m_tok),
        json={"status": "completed"},
    ).status_code == 409

    # Son cannot confirm on mother's behalf
    assert client.post(f"/api/v1/actions/{cid}/confirm", headers=_auth(son_tok)).status_code == 403

    # Mother confirms -> now authorized
    confirmed = client.post(f"/api/v1/actions/{cid}/confirm", headers=_auth(m_tok))
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "authorized"
