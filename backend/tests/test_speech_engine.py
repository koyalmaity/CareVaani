"""Tests for CareVaani SpeechEngine, ProactiveEngine, text_cleaner, and /voice/* endpoints."""

from __future__ import annotations

import asyncio
from datetime import datetime

from app.engine.speech import (
    ProactiveEngine,
    SpeechEngine,
    SpeechSettings,
    build_stt,
    build_tts,
)
from app.engine.speech.text_cleaner import clean_for_speech
from app.routers import voice_routes


def _make_test_engine(brain_fn=None, emergency_detector=None, on_emergency=None, on_call=None):
    settings = SpeechSettings(stt_provider="mock", tts_provider="mock", default_language="hi")
    proactive = ProactiveEngine(settings)
    engine = SpeechEngine(
        stt=build_stt(settings),
        tts=build_tts(settings),
        brain=brain_fn or (lambda uid, text, lang: f"Echo: {text}"),
        settings=settings,
        proactive=proactive,
        emergency_detector=emergency_detector,
        on_emergency=on_emergency,
        on_call_family=on_call,
    )
    return engine, proactive


def test_clean_for_speech_formats_for_elder_listening():
    raw = "**BP** pill: take 5 mg now! https://example.com 😊\n- Drink water.\n- Rest well.\n- Eat light.\n- Doctor se pooch lijiye."
    cleaned = clean_for_speech(raw, language="en", max_sentences=4)
    assert "https://" not in cleaned
    assert "**" not in cleaned
    assert "blood pressure" in cleaned
    assert "milligram" in cleaned
    assert "Doctor se pooch lijiye." in cleaned

    hi_cleaned = clean_for_speech("Asha Sharma, take 5 mg BP pill at 08:00 or call 112.", language="hi")
    assert "आशा शर्मा" in hi_cleaned
    assert "सुबह 8 बजे" in hi_cleaned
    assert "एक एक दो" in hi_cleaned
    assert "ब्लड प्रेशर" in hi_cleaned

    mr_cleaned = clean_for_speech("CareVaani: 5 mg BP at 08:00 or call 14567.", language="mr")
    assert "केअरवाणी" in mr_cleaned
    assert "सकाळी 8 वाजता" in mr_cleaned
    assert "एक चार पाच सहा सात" in mr_cleaned
    assert "रक्तदाब" in mr_cleaned


def test_speech_engine_local_intents_and_emergency():
    called_family = []
    emergencies = []

    async def on_call(uid):
        called_family.append(uid)

    async def on_emerg(uid, txt):
        emergencies.append((uid, txt))

    engine, proactive = _make_test_engine(
        emergency_detector=lambda txt: "chest pain" in txt.lower(),
        on_emergency=on_emerg,
        on_call=on_call,
    )
    proactive.set_family_name("u1", "Rohan")

    # Empty audio -> repeat prompt
    turn_empty = asyncio.run(engine.handle_audio("u1", b"", "audio/wav", language_hint="en"))
    assert turn_empty.needs_repeat is True
    assert turn_empty.audio is not None

    # Boredom local intent
    turn_bored = asyncio.run(engine.handle_text("u1", "I feel lonely and bore ho raha hai", "en"))
    assert turn_bored.source == "local"
    assert len(turn_bored.reply_text) > 5

    # Tech tip local intent
    turn_tech = asyncio.run(engine.handle_text("u1", "WhatsApp video call kaise kare?", "hi"))
    assert turn_tech.source == "local"

    # Call family local intent
    turn_call = asyncio.run(engine.handle_text("u1", "Please call my son beta", "en"))
    assert turn_call.source == "local"
    assert "Rohan" in turn_call.reply_text
    assert called_family == ["u1"]

    # Emergency always wins
    turn_sos = asyncio.run(engine.handle_text("u1", "I have chest pain", "en"))
    assert turn_sos.emergency is True
    assert turn_sos.source == "system"
    assert len(emergencies) == 1


def test_proactive_engine_tick_and_announcements():
    engine, proactive = _make_test_engine()
    proactive.note_interaction("u2", "en")
    proactive.note_family_call("u2")
    now = datetime(2026, 11, 30, 8, 30)
    proactive.add_medicine("u2", "BP", "08:30")

    asyncio.run(proactive.tick(now))
    items = asyncio.run(engine.announcements_for("u2"))
    assert len(items) == 1
    ann, clip = items[0]
    assert ann.kind == "medicine"
    assert "BP" in ann.text
    assert clip is not None


def test_voice_routes_endpoints(client):
    engine, proactive = _make_test_engine(
        emergency_detector=lambda txt: "chest pain" in txt.lower()
    )
    voice_routes.set_engine(engine)

    # Greet
    greet = client.post(
        "/voice/greet",
        data={"user_id": "1", "name": "Asha", "language": "hi-IN"},
    )
    assert greet.status_code == 200
    assert greet.json()["language"] == "hi"
    assert greet.json()["reply_audio_b64"] is not None

    # Talk (MockSTT treats bytes as UTF-8 text)
    talk = client.post(
        "/voice/talk",
        data={"user_id": "1", "language_hint": "en-IN"},
        files={"audio": ("sample.wav", b"Hello CareVaani", "audio/wav")},
    )
    assert talk.status_code == 200
    body = talk.json()
    assert body["heard"] == "Hello CareVaani"
    assert body["reply_audio_b64"] is not None

    # Talk stream
    stream = client.post(
        "/voice/talk/stream",
        data={"user_id": "1", "language_hint": "en"},
        files={"audio": ("sos.wav", b"I have chest pain", "audio/wav")},
    )
    assert stream.status_code == 200
    assert stream.headers.get("x-emergency") == "true"

    # Announcements
    proactive.add_medicine("1", "Vitamin D3", datetime.now().strftime("%H:%M"))
    asyncio.run(proactive.tick(datetime.now()))
    anns = client.get("/voice/announcements?user_id=1")
    assert anns.status_code == 200
    assert len(anns.json()) >= 1

    # Speak
    spk = client.post("/voice/speak", data={"text": "Take 5 mg now", "language": "en"})
    assert spk.status_code == 200
    assert spk.json()["reply_audio_b64"] is not None


def test_knowledge_base_multilingual_and_api_voice_message(client):
    from tests.helpers import register_user

    auth = register_user(client, "kbuser@example.com", "Suresh Patel", role="elder")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    # Helpline query in Hindi via /api/voice/message
    r_hi = client.post(
        "/api/voice/message",
        json={"text": "हेल्पलाइन नंबर बताइए", "language": "hi-IN"},
        headers=headers,
    )
    assert r_hi.status_code == 200
    b_hi = r_hi.json()
    assert "112" in b_hi["reply_text"]
    assert "14567" in b_hi["reply_text"]
    assert b_hi["source"] == "speech_engine_local"
    assert b_hi["reply_audio_b64"] is not None

    # Missed dose safety query in Marathi
    r_mr = client.post(
        "/api/voice/message",
        json={"text": "औषध विसरलो तर काय करावे", "language": "mr-IN"},
        headers=headers,
    )
    assert r_mr.status_code == 200
    b_mr = r_mr.json()
    assert "दोन डोस" in b_mr["reply_text"]
    assert b_mr["disclaimer"] is not None

    # Loneliness / boredom handled by SpeechEngine local companion suggestions
    r_lonely = client.post(
        "/api/voice/message",
        json={"text": "I feel lonely today", "language": "en-IN"},
        headers=headers,
    )
    assert r_lonely.status_code == 200
    assert r_lonely.json()["source"] == "speech_engine_local"
    assert r_lonely.json()["reply_audio_b64"] is not None

