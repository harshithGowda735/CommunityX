import os
import uuid

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://sakhie:sakhie@127.0.0.1:5433/sakhie")

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def _register(role: str, name: str):
    email = f"g3-{role}-{uuid.uuid4().hex[:8]}@test.sakhie.local"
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


def test_memory_lifecycle_contradiction_and_consent():
    son_tok, son, _ = _register("son", "Harshith")
    stranger_tok, _, _ = _register("son", "Stranger")
    m_tok, mother, m_email = _register("mother", "Amma")

    # Pair son & mother
    rel = client.post("/api/v1/families/request", headers=_auth(son_tok), json={"mother_email": m_email}).json()
    client.post(f"/api/v1/families/{rel['id']}/accept", headers=_auth(m_tok))

    # 1. Create pending memory candidate (mother only)
    c_res = client.post(
        "/api/v1/memories/candidates",
        headers=_auth(m_tok),
        json={
            "mother_id": mother["id"],
            "category": "preference",
            "content": "You usually enjoy coffee after breakfast.",
            "confidence": "needs_confirmation",
            "shared_with_family": True,
        },
    )
    assert c_res.status_code == 201, c_res.text
    mem_id = c_res.json()["memory"]["id"]
    assert c_res.json()["memory"]["status"] == "pending"

    # Unconfirmed candidate excluded from normal retrieval
    ret_before = client.get(
        f"/api/v1/memories/retrieve?mother_id={mother['id']}&query=coffee",
        headers=_auth(m_tok),
    )
    assert ret_before.status_code == 200
    assert ret_before.json()["items"] == []

    # Duplicate detection
    dup = client.post(
        "/api/v1/memories/candidates",
        headers=_auth(m_tok),
        json={
            "mother_id": mother["id"],
            "category": "preference",
            "content": "You usually enjoy coffee after breakfast!",
        },
    )
    assert dup.status_code == 201
    assert dup.json()["duplicate"] is True

    # Son CANNOT create, confirm, edit, archive, or forget mother's memories
    assert client.post(
        "/api/v1/memories/candidates",
        headers=_auth(son_tok),
        json={"mother_id": mother["id"], "category": "preference", "content": "Injected by son"},
    ).status_code == 403
    assert client.post(f"/api/v1/memories/{mem_id}/confirm", headers=_auth(son_tok)).status_code == 403
    assert client.patch(f"/api/v1/memories/{mem_id}", headers=_auth(son_tok), json={"content": "Changed"}).status_code == 403
    assert client.post(f"/api/v1/memories/{mem_id}/archive", headers=_auth(son_tok)).status_code == 403
    assert client.post(f"/api/v1/memories/{mem_id}/forget", headers=_auth(son_tok), json={"confirmed": True}).status_code == 403

    # Cross-family access denied
    assert client.get(f"/api/v1/memories?mother_id={mother['id']}", headers=_auth(stranger_tok)).status_code == 403

    # Mother confirms memory -> now retrievable for relevant query only
    conf = client.post(f"/api/v1/memories/{mem_id}/confirm", headers=_auth(m_tok), json={"note": "Yes"})
    assert conf.status_code == 200
    assert conf.json()["status"] == "confirmed"

    ret_relevant = client.get(
        f"/api/v1/memories/retrieve?mother_id={mother['id']}&query=What do I drink after breakfast coffee?",
        headers=_auth(m_tok),
    )
    assert len(ret_relevant.json()["items"]) == 1
    assert "coffee" in ret_relevant.json()["items"][0]["content"].lower()

    ret_irrelevant = client.get(
        f"/api/v1/memories/retrieve?mother_id={mother['id']}&query=weather forecast tomorrow",
        headers=_auth(m_tok),
    )
    assert ret_irrelevant.json()["items"] == []

    # Default memory_sharing is TRUE -> son sees confirmed shared memory (without internal confidence score)
    son_visible = client.get(f"/api/v1/memories?mother_id={mother['id']}", headers=_auth(son_tok))
    assert son_visible.status_code == 200
    assert son_visible.json()["sharing_enabled"] is True
    assert len(son_visible.json()["items"]) == 1
    assert "confidence" not in son_visible.json()["items"][0]

    # When mother disables memory_sharing -> son sees empty list
    client.put(
        f"/api/v1/mothers/{mother['id']}/consent",
        headers=_auth(m_tok),
        json={"memory_sharing": False},
    )
    son_hidden = client.get(f"/api/v1/memories?mother_id={mother['id']}", headers=_auth(son_tok))
    assert son_hidden.status_code == 200
    assert son_hidden.json()["sharing_enabled"] is False
    assert son_hidden.json()["items"] == []

    # Re-enable for rest of test
    client.put(
        f"/api/v1/mothers/{mother['id']}/consent",
        headers=_auth(m_tok),
        json={"memory_sharing": True},
    )

    # Contradiction detection: "I have stopped drinking coffee."
    contra = client.post(
        "/api/v1/memories/candidates",
        headers=_auth(m_tok),
        json={
            "mother_id": mother["id"],
            "category": "preference",
            "content": "I have stopped drinking coffee.",
        },
    )
    assert contra.status_code == 201
    assert contra.json()["contradiction_of_id"] == mem_id
    contra_id = contra.json()["memory"]["id"]

    # Confirm contradiction -> supersedes old memory
    conf2 = client.post(
        f"/api/v1/memories/{contra_id}/confirm",
        headers=_auth(m_tok),
        json={"supersede_existing": True},
    )
    assert conf2.status_code == 200
    old_after = client.get(f"/api/v1/memories/{mem_id}", headers=_auth(m_tok))
    assert old_after.json()["status"] == "superseded"

    # Correction increments version
    corr = client.patch(
        f"/api/v1/memories/{contra_id}",
        headers=_auth(m_tok),
        json={"content": "I now prefer warm ginger tea after breakfast."},
    )
    assert corr.status_code == 200
    assert corr.json()["version"] == 2

    # Forget requires explicit confirmed=true
    assert client.post(
        f"/api/v1/memories/{contra_id}/forget",
        headers=_auth(m_tok),
        json={"confirmed": False},
    ).status_code == 400
    fg = client.post(
        f"/api/v1/memories/{contra_id}/forget",
        headers=_auth(m_tok),
        json={"confirmed": True},
    )
    assert fg.status_code == 200
    assert fg.json()["status"] == "deleted"
