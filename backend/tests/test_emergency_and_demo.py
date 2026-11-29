"""Tests for emergency phrase detection, mock notification labelling, health guidance, and demo assistant."""

from tests.helpers import register_user


def test_emergency_sos_and_simulated_label(client):
    auth = register_user(client, "sos@example.com", "Gopal Verma")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    client.post(
        "/api/emergency/contacts",
        json={"name": "Anita Verma", "relationship_label": "Daughter", "phone": "+91-9876500001", "is_primary": True},
        headers=headers,
    )

    phrase_res = client.post(
        "/api/emergency/check-phrase",
        json={"text": "I am having severe chest pain"},
        headers=headers,
    )
    assert phrase_res.status_code == 200
    assert phrase_res.json()["is_emergency"] is True
    assert phrase_res.json()["emergency_number"] == "112"

    sos = client.post(
        "/api/emergency/sos",
        json={"reason": "Chest pain reported"},
        headers=headers,
    )
    assert sos.status_code == 200
    data = sos.json()
    assert data["emergency_number"] == "112"
    assert data["is_simulated"] is True
    assert data["notification_label"] == "SIMULATED ALERT — No real message was sent."
    assert "SIMULATED ALERT — No real message was sent." in data["contacts_notified"][0]


def test_demo_assistant_medicine_prompt_never_assumes_dosage(client):
    auth = register_user(client, "voice@example.com", "Lata Kulkarni")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    res = client.post(
        "/api/voice/message",
        json={"text": "Mujhe subah 8 baje BP ki dawa yaad dilana.", "language": "en-IN"},
        headers=headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["requires_confirmation"] is True
    assert "dosage" in body["reply_text"].lower()
    assert body["mode"] == "demo_assistant"

    # Confirm no medicine was silently auto-saved
    meds = client.get("/api/medicines", headers=headers).json()
    assert len(meds) == 0


def test_demo_assistant_emergency_escalation(client):
    auth = register_user(client, "voicesos@example.com", "Prakash Iyer")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    res = client.post(
        "/api/voice/message",
        json={"text": "I have difficulty breathing please help me", "language": "en-IN"},
        headers=headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["is_emergency"] is True
    assert "112" in body["reply_text"]
    assert body["emergency_details"]["is_simulated"] is True


def test_health_guidance_non_diagnostic_disclaimer(client):
    auth = register_user(client, "health@example.com", "Usha Nair")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    res = client.post(
        "/api/health/guidance",
        json={"symptoms": "mild headache", "severity": "mild", "language": "en-IN"},
        headers=headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["is_emergency"] is False
    assert "not a replacement" in body["disclaimer"].lower()

