"""Tests for backend startup, DB connectivity, engine boundary status, and auth."""

from pathlib import Path

from tests.helpers import register_user


def test_remaining_unimplemented_engine_modules_stay_empty():
    engine_dir = Path(__file__).resolve().parent.parent / "app" / "engine"
    speech_dir = engine_dir / "speech"
    actions_dir = engine_dir / "actions"
    assert (speech_dir / "speech_engine.py").stat().st_size > 0
    assert (actions_dir / "action_engine.py").stat().st_size > 0

    remaining_py_files = [
        p
        for p in engine_dir.rglob("*.py")
        if speech_dir not in p.parents and actions_dir not in p.parents
    ]
    assert len(remaining_py_files) == 28
    for py_file in remaining_py_files:
        assert py_file.stat().st_size == 0, f"Unimplemented engine file must remain empty: {py_file}"


def test_health_and_frontend_home(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["speech_engine"] == "initialized"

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

    # Phone number registration & login
    reg_phone = client.post(
        "/api/auth/register",
        json={
            "email": "phoneuser@example.com",
            "full_name": "Phone User",
            "password": "StrongPassword123!",
            "role": "elder",
            "phone": "+91-9898989898",
        },
    )
    assert reg_phone.status_code == 201
    login_phone = client.post(
        "/api/auth/login",
        json={"identifier": "9898989898", "password": "StrongPassword123!"},
    )
    assert login_phone.status_code == 200
    assert login_phone.json()["user"]["email"] == "phoneuser@example.com"

    # Phone-only registration with age & Marathi language preference -> login -> retrieve saved language
    reg_phone_only = client.post(
        "/api/auth/register",
        json={
            "identifier": "+91-9812345678",
            "full_name": "Kaka Patil",
            "password": "StrongPassword123!",
            "role": "elder",
            "preferred_language": "mr-IN",
            "age": 72,
        },
    )
    assert reg_phone_only.status_code == 201, reg_phone_only.text
    token_mr = reg_phone_only.json()["access_token"]
    prof_res = client.get("/api/users/profile", headers={"Authorization": f"Bearer {token_mr}"})
    assert prof_res.status_code == 200
    assert prof_res.json()["preferred_language"] == "mr-IN"
    assert prof_res.json()["age"] == 72

    login_phone_only = client.post(
        "/api/auth/login",
        json={"identifier": "9812345678", "password": "StrongPassword123!"},
    )
    assert login_phone_only.status_code == 200
    assert login_phone_only.json()["user"]["full_name"] == "Kaka Patil"

    # Forgot password endpoint
    fp = client.post("/api/auth/forgot-password", json={"identifier": "kamla@example.com"})
    assert fp.status_code == 200
    assert fp.json()["status"] == "recorded"


def test_demo_login_works_without_api_keys(client):
    res = client.post("/api/auth/demo-login?role=elder")
    assert res.status_code == 200
    assert res.json()["user"]["role"] == "elder"
