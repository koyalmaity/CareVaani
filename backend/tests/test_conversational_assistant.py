"""Master Part 14 tests: Knowledge Base validation, conversation context, deduplication, and emergency safety."""

from unittest.mock import patch

from tests.helpers import register_user


def test_1_and_6_followup_context_and_medicine_confirmation_safety(client):
    auth = register_user(client, "conv1@example.com", "आशा शर्मा", role="elder")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    # Turn 1: Generic medicine reminder request without name/dosage
    r1 = client.post(
        "/api/voice/message",
        json={"request_id": "req-m1", "message": "मुझे सुबह 8 बजे दवाई याद दिलाना।", "language": "hi-IN"},
        headers=headers,
    )
    assert r1.status_code == 200
    b1 = r1.json()
    conv_id = b1["conversation_id"]
    assert b1["request_id"] == "req-m1"
    assert b1["response_id"]
    assert b1["requires_confirmation"] is True
    assert "किस दवाई" in b1["answer"]
    assert len(client.get("/api/medicines", headers=headers).json()) == 0

    # Turn 2: Follow-up answer naming the medicine ("बीपी की।")
    r2 = client.post(
        "/api/voice/message",
        json={"request_id": "req-m2", "conversation_id": conv_id, "message": "बीपी की।", "language": "hi-IN"},
        headers=headers,
    )
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["conversation_id"] == conv_id
    assert "बीपी" in b2["answer"]
    assert "कितनी खुराक" in b2["answer"]
    assert len(client.get("/api/medicines", headers=headers).json()) == 0

    # Turn 3: Provide dosage -> readback & explicit confirmation required BEFORE saving
    r3 = client.post(
        "/api/voice/message",
        json={"request_id": "req-m3", "conversation_id": conv_id, "message": "एक गोली।", "language": "hi-IN"},
        headers=headers,
    )
    assert r3.status_code == 200
    b3 = r3.json()
    assert b3["requires_confirmation"] is True
    assert "सुबह 8 बजे" in b3["answer"]
    assert "एक गोली" in b3["answer"]
    assert len(client.get("/api/medicines", headers=headers).json()) == 0

    # Turn 4: Explicit confirmation ("हाँ।") -> saved in DB once
    r4 = client.post(
        "/api/voice/message",
        json={"request_id": "req-m4", "conversation_id": conv_id, "message": "हाँ।", "language": "hi-IN"},
        headers=headers,
    )
    assert r4.status_code == 200
    b4 = r4.json()
    assert b4["action_executed"]["type"] == "medicine_created"
    assert "सेव कर दिया गया है" in b4["answer"]
    meds = client.get("/api/medicines", headers=headers).json()
    assert len(meds) == 1
    assert meds[0]["dosage"] == "एक गोली"

    # Part 14C: Duplicate request with identical request_id returns exact stored response idempotently
    r4_dup = client.post(
        "/api/voice/message",
        json={"request_id": "req-m4", "conversation_id": conv_id, "message": "हाँ।", "language": "hi-IN"},
        headers=headers,
    )
    assert r4_dup.status_code == 200
    assert r4_dup.json()["response_id"] == b4["response_id"]
    assert len(client.get("/api/medicines", headers=headers).json()) == 1

    # Verify conversation history has no duplicate messages
    conv_detail = client.get(f"/api/history/conversations/{conv_id}", headers=headers).json()
    assert len(conv_detail["messages"]) == 8  # 4 user + 4 assistant

    # Follow-up modification of previously created reminder
    r5 = client.post(
        "/api/voice/message",
        json={"request_id": "req-m5", "conversation_id": conv_id, "message": "उसका समय बदल दो 9 बजे", "language": "hi-IN"},
        headers=headers,
    )
    assert r5.status_code == 200
    assert "9 बजे" in r5.json()["answer"]

    # DB lookup separates personal records from KB
    r6 = client.post(
        "/api/voice/message",
        json={"conversation_id": conv_id, "message": "What medicines have I added?", "language": "en-IN"},
        headers=headers,
    )
    assert r6.status_code == 200
    assert r6.json()["knowledge_found"] is True
    assert r6.json()["source"] == "app_db:medicines"
    assert "बीपी" in r6.json()["answer"]


def test_knowledge_base_strict_validation_and_fallbacks(client):
    auth = register_user(client, "kbstrict@example.com", "रमेश वर्मा", role="elder")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    # 1. Question whose answer exists in KB
    r_aml = client.post(
        "/api/voice/message",
        json={"message": "Tell me about Amlodipine", "language": "en-IN"},
        headers=headers,
    )
    assert r_aml.status_code == 200
    b_aml = r_aml.json()
    conv_id = b_aml["conversation_id"]
    assert b_aml["knowledge_found"] is True
    assert b_aml["fallback_used"] is False
    assert "blood pressure" in b_aml["answer"].lower()
    assert b_aml["source"] == "carevaani_knowledge_base:medicine_amlodipine"

    # 6. Follow-up resolving "its" -> Amlodipine, but side_effects is missing in KB -> strict unavailable fallback
    r_side = client.post(
        "/api/voice/message",
        json={"conversation_id": conv_id, "message": "What are its side effects?", "language": "en-IN"},
        headers=headers,
    )
    assert r_side.status_code == 200
    b_side = r_side.json()
    assert b_side["knowledge_found"] is False
    assert b_side["fallback_used"] is True
    assert b_side["source"] is None
    assert b_side["intent"] == "knowledge_unavailable"
    assert b_side["answer"] == "Sorry, this particular information is not available in my knowledge base."

    # 3. Partially available compound request
    r_partial = client.post(
        "/api/voice/message",
        json={"message": "Tell me about Amlodipine and its side effects", "language": "en-IN"},
        headers=headers,
    )
    assert r_partial.status_code == 200
    b_part = r_partial.json()
    assert b_part["knowledge_found"] is True
    assert b_part["intent"] == "knowledge_partial"
    assert "blood pressure" in b_part["answer"].lower()
    assert "not available in my knowledge base" in b_part["answer"]

    # 2, 4, 5, 7, 8, 9: Unavailable questions across English, Hindi, Marathi
    unavailable_cases = [
        ("Tell me the history of a particular village.", "en-IN", "Sorry, this particular information is not available in my knowledge base."),
        ("Who won a particular competition yesterday?", "en-IN", "Sorry, this particular information is not available in my knowledge base."),
        ("भारत की राजधानी क्या है?", "hi-IN", "क्षमा कीजिए, यह जानकारी मेरे नॉलेज बेस में उपलब्ध नहीं है।"),
        ("आज मौसम कैसा है?", "hi-IN", "क्षमा कीजिए, यह जानकारी मेरे नॉलेज बेस में उपलब्ध नहीं है।"),
        ("एका गावाचा इतिहास सांगा.", "mr-IN", "माफ करा, ही विशिष्ट माहिती माझ्या नॉलेज बेसमध्ये उपलब्ध नाही."),
    ]
    for q_text, q_lang, expected_fallback in unavailable_cases:
        res = client.post(
            "/api/voice/message",
            json={"message": q_text, "language": q_lang},
            headers=headers,
        )
        assert res.status_code == 200
        body = res.json()
        assert body["knowledge_found"] is False
        assert body["fallback_used"] is True
        assert body["source"] is None
        assert body["intent"] == "knowledge_unavailable"
        assert body["answer"] == expected_fallback


def test_claude_grounding_rejects_ungrounded_numbers(client):
    from app.services.demo_assistant_service import _is_grounded_in_evidence

    evidence = "For any medical emergency in India, call 112. Elder Line is 14567."
    assert _is_grounded_in_evidence("Please call 112 or Elder Line 14567.", evidence) is True
    assert _is_grounded_in_evidence("Take 500 mg tablet twice and call 999.", evidence) is False

    auth = register_user(client, "claude_guard@example.com", "सीता देवी", role="elder")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}
    with patch("app.services.demo_assistant_service._call_claude_grounded", return_value=None):
        res = client.post(
            "/api/voice/message",
            json={"message": "Tell me about Amlodipine", "language": "en-IN"},
            headers=headers,
        )
        assert res.status_code == 200
        assert res.json()["knowledge_found"] is True


def test_3_marathi_multiturn_language_consistency(client):
    auth = register_user(client, "conv3@example.com", "मीना देशमुख", role="elder")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    r1 = client.post(
        "/api/voice/message",
        json={"message": "मला डोके दुखत आहे.", "language": "mr-IN"},
        headers=headers,
    )
    assert r1.status_code == 200
    b1 = r1.json()
    conv_id = b1["conversation_id"]
    assert b1["language"] == "mr-IN"
    assert "विश्रांती" in b1["answer"]
    assert "केअरवाणी" in (b1["disclaimer"] or "")

    r2 = client.post(
        "/api/voice/message",
        json={"conversation_id": conv_id, "message": "मला सकाळी आठ वाजता औषधाची आठवण करून द्या.", "language": "mr-IN"},
        headers=headers,
    )
    assert r2.status_code == 200
    assert r2.json()["language"] == "mr-IN"
    assert "कोणत्या औषधाची" in r2.json()["answer"]


def test_4_and_5_appointment_db_queries_and_user_isolation(client):
    auth_a = register_user(client, "conv4a@example.com", "गोपाल जोशी", role="elder")
    headers_a = {"Authorization": f"Bearer {auth_a['access_token']}"}

    r1 = client.post(
        "/api/voice/message",
        json={"message": "मुझे कल डॉक्टर के पास जाना है।", "language": "hi-IN"},
        headers=headers_a,
    )
    assert r1.status_code == 200
    conv1_id = r1.json()["conversation_id"]
    assert "समय" in r1.json()["answer"]

    r2 = client.post(
        "/api/voice/message",
        json={"conversation_id": conv1_id, "message": "सुबह 10 बजे।", "language": "hi-IN"},
        headers=headers_a,
    )
    assert r2.status_code == 200
    assert r2.json()["action_executed"]["type"] == "appointment_created"

    # Authorized DB lookup for next appointment
    r_appt = client.post(
        "/api/voice/message",
        json={"message": "What is my next appointment?", "language": "en-IN"},
        headers=headers_a,
    )
    assert r_appt.status_code == 200
    assert r_appt.json()["knowledge_found"] is True
    assert r_appt.json()["source"] == "app_db:appointments"

    # Authorized DB lookup for tasks
    r_tasks = client.post(
        "/api/voice/message",
        json={"message": "Have I completed today's tasks?", "language": "en-IN"},
        headers=headers_a,
    )
    assert r_tasks.status_code == 200
    assert r_tasks.json()["source"] == "app_db:tasks"

    # Cross-user isolation: another user cannot access auth_a's conversation_id or user_id
    auth_b = register_user(client, "conv4b@example.com", "अन्य उपयोगकर्ता", role="elder")
    headers_b = {"Authorization": f"Bearer {auth_b['access_token']}"}
    assert (
        client.post(
            "/api/voice/message",
            json={"conversation_id": conv1_id, "message": "What medicines have I added?", "language": "en-IN"},
            headers=headers_b,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/voice/message",
            json={"user_id": auth_a["user"]["id"], "message": "What medicines have I added?", "language": "en-IN"},
            headers=headers_b,
        ).status_code
        == 403
    )


def test_emergency_bypasses_kb_validation(client):
    auth = register_user(client, "emerg_kb@example.com", "हरिभाऊ काका", role="elder")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    for phrase, lang in [
        ("I have severe chest pain", "en-IN"),
        ("I have difficulty breathing", "en-IN"),
        ("Face drooping and stroke symptoms", "en-IN"),
        ("Heavy bleeding please help", "en-IN"),
        ("अचानक खूप रक्तस्राव होत आहे", "mr-IN"),
    ]:
        res = client.post(
            "/api/voice/message",
            json={"message": phrase, "language": lang},
            headers=headers,
        )
        assert res.status_code == 200
        body = res.json()
        assert body["is_emergency"] is True
        assert body["fallback_used"] is False
        assert "112" in body["answer"]


def test_added_medicine_schedule_reminder_and_dose_taken_qa(client):
    auth = register_user(client, "medqa@example.com", "सुधा जोशी", role="elder")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    # Add a saved medicine in DB so confirmation actions operate cleanly
    med_res = client.post(
        "/api/medicines",
        json={
            "name": "Amlodipine",
            "dosage": "5 mg",
            "schedules": [{"time_of_day": "08:00", "frequency": "daily", "reminder_enabled": True}],
        },
        headers=headers,
    )
    assert med_res.status_code == 201

    # 1. Which medicines should I take today? (en-IN, hi-IN, mr-IN)
    for query, lang, expected in [
        (
            "Which medicines should I take today?",
            "en-IN",
            "I can check your saved medicine schedule and tell you which medicines are scheduled for today.",
        ),
        (
            "आज मुझे कौन-सी दवाइयाँ लेनी हैं?",
            "hi-IN",
            "मैं आपकी सेव की गई दवाइयों की समय-सारणी देखकर बता सकती हूँ कि आज कौन-सी दवाइयाँ निर्धारित हैं।",
        ),
        (
            "आज कोणती औषधे घ्यायची आहेत?",
            "mr-IN",
            "मी तुमच्या सेव केलेल्या औषधांच्या वेळापत्रकानुसार आज कोणती औषधे ठरलेली आहेत ते सांगू शकते।",
        ),
    ]:
        r = client.post("/api/voice/message", json={"message": query, "language": lang}, headers=headers)
        assert r.status_code == 200
        assert expected in r.json()["answer"]

    # 2. Remind me to take my medicine. (en-IN, hi-IN, mr-IN)
    for query, lang, expected in [
        (
            "Remind me to take my medicine.",
            "en-IN",
            "Certainly. I found your saved medicine schedule. Would you like me to set a reminder for the scheduled time?",
        ),
        (
            "मुझे दवाई की याद दिलाना।",
            "hi-IN",
            "ज़रूर। मुझे आपकी सेव की गई दवा की समय-सारणी मिल गई है। क्या आप निर्धारित समय पर रिमाइंडर सेट करना चाहते हैं?",
        ),
        (
            "मला औषधाची आठवण करून द्या.",
            "mr-IN",
            "नक्कीच. मला तुमचे सेव केलेले औषधांचे वेळापत्रक मिळाले आहे. तुम्हाला ठरलेल्या वेळी रिमाइंडर सेट करायचा आहे का?",
        ),
    ]:
        r = client.post("/api/voice/message", json={"message": query, "language": lang}, headers=headers)
        assert r.status_code == 200
        assert r.json()["answer"] == expected
        assert r.json()["requires_confirmation"] is True

    # 3. I have taken my medicine. (en-IN, hi-IN, mr-IN) -> asks confirmation, never auto-marks!
    conv_en = None
    for query, lang, expected in [
        (
            "I have taken my medicine.",
            "en-IN",
            "Thank you for confirming. Would you like me to mark this scheduled dose as taken?",
        ),
        (
            "मैंने अपनी दवाई ले ली है।",
            "hi-IN",
            "पुष्टि करने के लिए धन्यवाद। क्या आप चाहेंगे कि मैं इस निर्धारित खुराक को ली गई दवा के रूप में दर्ज करूँ?",
        ),
        (
            "मी माझे औषध घेतले आहे.",
            "mr-IN",
            "पुष्टी केल्याबद्दल धन्यवाद. ही औषधाची निर्धारित मात्रा घेतल्याची नोंद करू का?",
        ),
    ]:
        r = client.post("/api/voice/message", json={"message": query, "language": lang}, headers=headers)
        assert r.status_code == 200
        assert r.json()["answer"] == expected
        assert r.json()["requires_confirmation"] is True
        if lang == "en-IN":
            conv_en = r.json()["conversation_id"]

    assert len(client.get("/api/medicines/dose-logs", headers=headers).json()) == 0

    # Explicit confirmation marks dose as taken
    confirm_res = client.post(
        "/api/voice/message",
        json={"conversation_id": conv_en, "message": "Yes", "language": "en-IN"},
        headers=headers,
    )
    assert confirm_res.status_code == 200
    assert confirm_res.json()["action_executed"]["type"] == "dose_confirmed"
    logs = client.get("/api/medicines/dose-logs", headers=headers).json()
    assert len(logs) == 1
    assert logs[0]["status"] == "taken"
