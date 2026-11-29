"""Tests for backend startup, DB connectivity, engine emptiness, and auth."""

from pathlib import Path

from tests.helpers import register_user


def test_engine_files_remain_completely_empty():
    engine_dir = Path(__file__).resolve().parent.parent / "app" / "engine"
    py_files = list(engine_dir.rglob("*.py"))
    assert len(py_files) == 37
    for py_file in py_files:
        assert py_file.stat().st_size == 0, f"Engine file must remain empty: {py_file}"


def test_health_and_frontend_home(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["assistant_mode"] == "demo_assistant"

    home = client.get("/")
    assert home.status_code == 200
    assert "CareVaani" in home.text


def test_register_login_and_me(client):
    reg = register_user(client, "kamla@example.com", "Kamla Devi", role="elder")
    token = reg["access_token"]
    assert reg["user"]["email"] == "kamla@example.com"

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Kamla Devi"

    login = client.post(
        "/api/auth/login",
        json={"email": "kamla@example.com", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    assert "access_token" in login.json()


def test_demo_login_works_without_api_keys(client):
    res = client.post("/api/auth/demo-login?role=elder")
    assert res.status_code == 200
    assert res.json()["user"]["role"] == "elder"

