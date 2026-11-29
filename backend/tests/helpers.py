"""Shared test helper functions."""

from fastapi.testclient import TestClient


def register_user(client: TestClient, email: str, name: str, role: str = "elder") -> dict:
    res = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "full_name": name,
            "password": "StrongPassword123!",
            "role": role,
            "preferred_language": "en-IN",
        },
    )
    assert res.status_code == 201, res.text
    return res.json()

