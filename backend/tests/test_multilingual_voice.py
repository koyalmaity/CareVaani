"""Tests for multilingual voice assistant behavior (mr-IN, hi-IN, en-IN) outside backend/app/engine/."""

from datetime import datetime, timedelta, timezone

from app.engine.speech import ProactiveEngine, SpeechEngine, SpeechSettings, build_stt, build_tts
from app.routers import voice_routes
from app.services.proactive_sync import sync_user_proactive
from tests.helpers import register_user


def test_marathi_voice_assistant_responses_and_no_english_fallback(client):
    auth = register_user(client, "marathi@example.com", "सुनीता कुलकर्णी", role="elder")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    # Update preferred language to mr-IN via profile endpoint
    prof = client.put("/api/users/profile", json={"preferred_language": "mr-IN"}, headers=headers)
    assert prof.status_code == 200
    assert prof.json()["preferred_language"] == "mr-IN"

    # Prompt from Section 10 using {"message": ..., "language": "mr-IN"}
    res = client.post(
        "/api/voice/message",
        json={
            "message": "मला सकाळी आठ वाजता औषधाची आठवण करून द्या.",
            "language": "mr-IN",
        },
        headers=headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["language"] == "mr-IN"
    assert body["requires_confirmation"] is True
    assert "कोणत्या औषधाची आठवण करून द्यायची आहे" in body["reply_text"]
    assert "please confirm" not in body["reply_text"].lower()

    # Marathi medicine reminder mentioning BP should still go to medicine reminder confirmation in Marathi
    bp_med = client.post(
        "/api/voice/message",
        json={"message": "मला बीपीच्या औषधाची आठवण करून द्या.", "language": "mr-IN"},
        headers=headers,
    )
    assert bp_med.status_code == 200
    assert "औषध" in bp_med.json()["reply_text"]
    assert bp_med.json()["language"] == "mr-IN"

    # Marathi health complaint uses Marathi guidance and Marathi disclaimer
    health = client.post(
        "/api/voice/message",
        json={"message": "मला आज खूप डोकेदुखी होत आहे.", "language": "mr-IN"},
        headers=headers,
    )
    assert health.status_code == 200
    h_body = health.json()
    assert h_body["language"] == "mr-IN"
    assert "विश्रांती" in h_body["reply_text"]
    assert h_body["disclaimer"] is not None
    assert "केअरवाणी" in h_body["disclaimer"]


def test_hindi_and_english_voice_assistant_responses(client):
    auth = register_user(client, "hindi_en@example.com", "रमेश शर्मा", role="elder")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    # Hindi test from Section 10
    hi_res = client.post(
        "/api/voice/message",
        json={"message": "मुझे सुबह आठ बजे दवाई याद दिलाना।", "language": "hi-IN"},
        headers=headers,
    )
    assert hi_res.status_code == 200
    hi_body = hi_res.json()
    assert hi_body["language"] == "hi-IN"
    assert hi_body["requires_confirmation"] is True
    assert "किस दवाई की याद दिलानी है" in hi_body["reply_text"]
    assert "dosage" not in hi_body["reply_text"].lower()

    # English test from Section 10
    en_res = client.post(
        "/api/voice/message",
        json={
            "message": "Remind me to take my medicine at eight in the morning.",
            "language": "en-IN",
        },
        headers=headers,
    )
    assert en_res.status_code == 200
    en_body = en_res.json()
    assert en_body["language"] == "en-IN"
    assert en_body["requires_confirmation"] is True
    assert "which medicine" in en_body["reply_text"].lower()


def test_proactive_sync_includes_marathi_medicine_and_appointment_reminders(client, db_session):
    settings = SpeechSettings(stt_provider="mock", tts_provider="mock", default_language="mr")
    proactive = ProactiveEngine(settings)
    engine = SpeechEngine(
        stt=build_stt(settings),
        tts=build_tts(settings),
        brain=lambda uid, text, lang: "ठीक आहे",
        settings=settings,
        proactive=proactive,
    )
    voice_routes.set_engine(engine)

    auth = register_user(
        client,
        "mr_proactive@example.com",
        "काका पाटील",
        role="elder",
    )
    headers = {"Authorization": f"Bearer {auth['access_token']}"}
    client.put("/api/users/profile", json={"preferred_language": "mr-IN"}, headers=headers)

    med = client.post(
        "/api/medicines",
        json={
            "name": "Amlodipine",
            "dosage": "5 mg",
            "schedules": [{"time_of_day": "08:00", "frequency": "daily", "reminder_enabled": True}],
        },
        headers=headers,
    )
    assert med.status_code == 201

    appt_dt = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    appt = client.post(
        "/api/appointments",
        json={"title": "BP Checkup", "doctor_name": "Dr. Deshmukh", "appointment_at": appt_dt},
        headers=headers,
    )
    assert appt.status_code == 201

    sync_user_proactive(db_session, auth["user"]["id"])
    user_reminders = [r for r in proactive.reminders if r.user_id == str(auth["user"]["id"])]
    med_reminders = [r for r in user_reminders if r.kind == "medicine"]
    appt_reminders = [r for r in user_reminders if r.kind == "appointment"]
    assert med_reminders and "mr" in med_reminders[0].texts
    assert "औषध" in med_reminders[0].texts["mr"]
    assert appt_reminders and "mr" in appt_reminders[0].texts
    assert "भेट" in appt_reminders[0].texts["mr"]
