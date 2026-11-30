"""Conversational Companion Assistant Service (outside backend/app/engine/).

Provides:
- Request-level idempotency (`request_id`) and unique `response_id` generation.
- Persistent per-user conversation sessions, ordered history, active topic, and
  pending slot state stored in `Conversation` and `Message.metadata_json`.
- Strict separation between authenticated user DB lookups and CareVaani's
  validated Knowledge Base (`knowledge_validator`).
- Independent emergency safety bypass (112 guidance) and non-assuming medicine
  / appointment / task safety workflows with duplicate-record prevention.
- Optional evidence-grounded Claude API phrasing when a valid CLAUDE_API_KEY is
  configured, with an explicit mock/KB fallback when unavailable.
"""

from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.conversation import Conversation, Message
from app.models.user import User
from app.schemas.appointment import AppointmentCreate
from app.schemas.emergency import EmergencyTriggerRequest
from app.schemas.medicine import (
    DoseConfirmRequest,
    MedicineCreate,
    MedicineScheduleCreate,
    MedicineUpdate,
)
from app.schemas.task import TaskCreate
from app.schemas.voice import AssistantMessageRequest, AssistantMessageResponse
from app.services import appointment_service, emergency_service, medicine_service, task_service
from app.services.knowledge_validator import (
    get_kb_unavailable_message,
    validate_and_retrieve,
)

log = logging.getLogger("carevaani.demo_assistant")

MEDICAL_DISCLAIMER = (
    "Important: CareVaani is a care companion and is NOT a replacement for qualified "
    "medical professionals. Never change medicine dosage without consulting your doctor."
)

LOCALIZED_DISCLAIMERS = {
    "en-IN": MEDICAL_DISCLAIMER,
    "hi-IN": (
        "महत्वपूर्ण: केयरवाणी केवल दैनिक देखभाल साथी है और यह डॉक्टर का विकल्प नहीं है। "
        "बिना डॉक्टर की सलाह के दवा की खुराक न बदलें।"
    ),
    "mr-IN": (
        "महत्त्वाचे: केअरवाणी ही केवळ दैनंदिन मदतनीस आहे आणि डॉक्टरांचा पर्याय नाही। "
        "डॉक्टरांच्या सल्ल्याशिवाय औषधाचा डोस बदलू नका."
    ),
}

HEALTH_COMPLAINT_KEYWORDS = (
    "pain", "fever", "headache", "dizzy", "dizziness", "cough", "cold", "nausea", "weak", "tired",
    "bukhar", "dard", "sirdard", "khansi", "jukam", "thakan", "kamzori", "dukh", "taap",
    "डोकेदुखी", "डोके दुख", "ताप", "चक्कर", "दुखत", "सर्दी", "खोकला",
    "सिर दर्द", "सिरदर्द", "बुखार", "दर्द", "खांसी", "जुकाम", "कमजोरी", "थकान",
)

MEDICINE_KEYWORDS = (
    "medicine", "tablet", "pill", "dose", "dawa", "dawai", "goli", "yaad dilana", "reminder",
    "दवा", "दवाई", "दवाइयाँ", "गोली", "औषध", "औषधे", "गोळी", "गोळ्या",
)

MODIFY_KEYWORDS = (
    "change", "modify", "update", "reschedule", "shift",
    "बदल", "बदलो", "बदला", "बदलना", "वेळ बदला", "समय बदल",
)

TASK_KEYWORDS = (
    "task", "tasks", "todo", "to-do", "kaam", "काम", "कामे", "टहलने", "चालायला",
)

APPOINTMENT_KEYWORDS = (
    "appointment", "appointments", "doctor", "checkup", "clinic", "hospital", "visit",
    "डॉक्टर", "डॉक्टरां", "अपॉइंटमेंट", "भेट", "भेटी", "दवाखाना",
)

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

_WORD_HOURS = {
    "एक": 1, "one": 1,
    "दो": 2, "दोन": 2, "two": 2,
    "तीन": 3, "three": 3,
    "चार": 4, "four": 4,
    "पांच": 5, "पाँच": 5, "पाच": 5, "five": 5,
    "छह": 6, "सहा": 6, "six": 6,
    "सात": 7, "seven": 7,
    "आठ": 8, "eight": 8,
    "नौ": 9, "नऊ": 9, "nine": 9,
    "दस": 10, "दहा": 10, "ten": 10,
    "ग्यारह": 11, "अकरा": 11, "eleven": 11,
    "बारह": 12, "बारा": 12, "twelve": 12,
}

_AFFIRMATIVE = {
    "yes", "yeah", "yep", "yup", "sure", "ok", "okay", "confirm", "confirmed",
    "save", "save it", "go ahead", "please do", "ha", "haan", "han", "ji", "ji haan",
    "theek hai", "thik hai", "kar do", "हो", "होय", "नक्की", "चालेल", "करा", "ठीक आहे",
    "हाँ", "हां", "जी", "जी हाँ", "ठीक है", "कर दो", "सहेज दो", "बिल्कुल",
}

_NEGATIVE = {
    "no", "nope", "nah", "cancel", "stop", "don't", "do not", "mat", "nahi", "nahin",
    "नहीं", "नको", "नाही", "रद्द", "मत करो", "रद्द करा",
}

_CASUAL_GREETING_RE = re.compile(
    r"^(hello|hi|hey|namaste|namaskar|good\s*(morning|afternoon|evening)|नमस्ते|नमस्कार|हॅलो|हेलो|कशी\s*आहेस|कैसी\s*हो|how\s*are\s*you)[!.\s?।]*$",
    re.I,
)

_LANGUAGE_NAMES = {
    "en-IN": "English",
    "hi-IN": "Hindi (हिन्दी, Devanagari script)",
    "mr-IN": "Marathi (मराठी, Devanagari script)",
}


def get_medical_disclaimer(language: str) -> str:
    """Return a non-diagnostic medical disclaimer in the requested language."""
    return LOCALIZED_DISCLAIMERS.get(language, MEDICAL_DISCLAIMER)


def _normalize_digits(text: str) -> str:
    return (text or "").translate(_DEVANAGARI_DIGITS)


def _strip_punct(text: str) -> str:
    return re.sub(r"[।.!?,'\"()]+", " ", text or "").strip()


def _is_affirmative(text: str) -> bool:
    clean = _strip_punct(text).lower()
    if clean in _AFFIRMATIVE:
        return True
    tokens = clean.split()
    return bool(tokens) and len(tokens) <= 3 and tokens[0] in _AFFIRMATIVE


def _is_negative(text: str) -> bool:
    clean = _strip_punct(text).lower()
    if clean in _NEGATIVE:
        return True
    tokens = clean.split()
    return bool(tokens) and len(tokens) <= 3 and tokens[0] in _NEGATIVE


def _parse_time_of_day(text: str) -> Optional[str]:
    """Extract HH:MM (24-hour) from English, Hindi, or Marathi time phrases."""
    norm = _normalize_digits(text).lower()
    hour: Optional[int] = None
    minute = 0

    m = re.search(r"(?:^|\s)(\d{1,2})\s*[:.]\s*(\d{2})\s*(am|pm)?(?=\s|$|[।.,!?])", norm)
    if m:
        hour, minute = int(m.group(1)), int(m.group(2))
        mer = m.group(3)
        if mer == "pm" and hour < 12:
            hour += 12
        elif mer == "am" and hour == 12:
            hour = 0
    else:
        m2 = re.search(r"(?:^|\s)(\d{1,2})\s*(am|pm|baje|बजे|वाजता)(?=\s|$|[।.,!?])", norm)
        if m2:
            hour = int(m2.group(1))
            mer = m2.group(2)
            if mer == "pm" and hour < 12:
                hour += 12
            elif mer == "am" and hour == 12:
                hour = 0
        else:
            for word, num in _WORD_HOURS.items():
                if re.search(rf"(?:^|\s){re.escape(word)}\s*(?:बजे|वाजता|baje|am|pm)(?=\s|$|[।.,!?])", norm):
                    hour = num
                    break
                if any(p in norm for p in ("सुबह", "शाम", "रात", "दोपहर", "सकाळी", "दुपारी", "संध्याकाळी", "रात्री")) and re.search(
                    rf"(?:^|\s){re.escape(word)}(?=\s|$|[।.,!?])", norm
                ):
                    hour = num
                    break

    if hour is None or hour > 23 or minute > 59:
        return None

    is_evening = any(w in norm for w in ("शाम", "रात", "संध्याकाळ", "रात्री", "evening", "night", "shaam", "raat", "pm"))
    is_afternoon = any(w in norm for w in ("दोपहर", "दुपार", "afternoon", "dopahar"))
    is_morning = any(w in norm for w in ("सुबह", "सकाळ", "सकाळी", "morning", "subah", "am"))

    if is_evening and 1 <= hour < 12:
        hour += 12
    elif is_afternoon and 1 <= hour <= 5:
        hour += 12
    elif is_morning and hour == 12:
        hour = 0

    return f"{hour:02d}:{minute:02d}"


def _format_time_spoken(hhmm: str, lang: str) -> str:
    """Format 24h HH:MM naturally for elder speech in the target language."""
    try:
        h, m = [int(x) for x in hhmm.split(":")]
    except Exception:
        return hhmm
    h12 = 12 if h % 12 == 0 else h % 12
    min_part = f":{m:02d}" if m else ""
    if lang == "hi-IN":
        period = "सुबह" if h < 12 else ("दोपहर" if h < 17 else ("शाम" if h < 20 else "रात"))
        return f"{period} {h12}{min_part} बजे"
    if lang == "mr-IN":
        period = "सकाळी" if h < 12 else ("दुपारी" if h < 17 else ("संध्याकाळी" if h < 20 else "रात्री"))
        return f"{period} {h12}{min_part} वाजता"
    suffix = "AM" if h < 12 else "PM"
    return f"{h12}:{m:02d} {suffix}"


def _parse_date_offset(text: str) -> Optional[int]:
    norm = text.lower()
    if any(w in norm for w in ("day after tomorrow", "परसों", "परवा")):
        return 2
    if any(w in norm for w in ("tomorrow", "कल", "उद्या", "kal")):
        return 1
    if any(w in norm for w in ("today", "आज", "aaj")):
        return 0
    return None


def _parse_frequency(text: str) -> str:
    norm = text.lower()
    if any(w in norm for w in ("twice", "two times", "दो बार", "दोनदा")):
        return "twice_daily"
    if any(w in norm for w in ("weekly", "हफ्ते", "सप्ताह", "आठवड्यातून")):
        return "weekly"
    return "daily"


def _extract_dosage(text: str, is_followup: bool = False) -> Optional[str]:
    norm = _normalize_digits(text).strip()
    m = re.search(
        r"\b(\d+(?:\.\d+)?)\s*(mg|mcg|g|ml|tablet|tablets|pill|pills|capsule|capsules|drop|drops|tsp|गोली|गोलियाँ|गोळी|गोळ्या)\b",
        norm,
        re.I,
    )
    if m:
        return f"{m.group(1)} {m.group(2)}"
    m_words = re.search(
        r"(एक|दो|दोन|आधी|अर्धी|तीन|half|one|two|1|2)\s*(गोली|गोलियाँ|गोळी|गोळ्या|tablet|tablets|pill|pills|चम्मच|चमचा|ml|mg)",
        norm,
        re.I,
    )
    if m_words:
        return f"{m_words.group(1)} {m_words.group(2)}"
    if is_followup and len(norm) <= 30 and not _is_affirmative(norm) and not _is_negative(norm):
        if any(w in norm.lower() for w in ("tablet", "pill", "mg", "ml", "गोली", "गोळी", "half", "आधी", "अर्धी", "1", "2")):
            return _strip_punct(norm)
    return None


def _extract_medicine_name(text: str, is_followup: bool = False) -> Optional[str]:
    """Extract an explicit medicine name; return None if user only said generic 'medicine'."""
    norm = _normalize_digits(text).strip()
    lower = norm.lower()

    named_patterns = [
        (
            r"\b(bp|blood\s*pressure)\b",
            lambda _m: "BP medicine"
            if "bp" in lower and not re.search(r"[\u0900-\u097F]", norm)
            else ("बीपी की दवाई" if any(w in lower for w in ("की", "दवा", "दवाई")) else "बीपीचे औषध"),
        ),
        (
            r"(बीपी\s*(च्या|की|ची|चे)?\s*(दवा|दवाई|गोली|औषधाची|औषध|गोळी)?)",
            lambda m: "बीपी की दवाई"
            if m.group(2) == "की" and not m.group(3)
            else ("बीपीचे औषध" if m.group(2) in ("ची", "चे", "च्या") else m.group(1).strip()),
        ),
        (r"(शुगर\s*(की|ची|चे)?\s*(दवा|दवाई|गोली|औषध|गोळी)?|साखर(ेची)?\s*(गोळी|औषध))", lambda m: m.group(1).strip()),
        (r"\b(diabetes|sugar|insulin|metformin|amlodipine|aspirin|paracetamol|crocin|dolo|thyroid|cholesterol|vitamin\s*d3?)\b", lambda m: m.group(1).strip()),
    ]
    for pat, builder in named_patterns:
        m = re.search(pat, norm, re.I)
        if m:
            candidate = builder(m)
            if candidate:
                return candidate

    if is_followup:
        cleaned = _strip_punct(norm)
        cleaned = re.sub(r"^(यह|ये|वो|ही|ती|my|the|take)\s+", "", cleaned, flags=re.I).strip()
        generic_only = {
            "dawa", "dawai", "medicine", "tablet", "pill", "dose",
            "दवा", "दवाई", "औषध", "गोली", "गोळी", "याद", "आठवण",
        }
        if cleaned and cleaned.lower() not in generic_only and len(cleaned) <= 60:
            return cleaned
    return None


def _is_informational_question(text: str) -> bool:
    norm = text.lower()
    return bool(
        re.search(
            r"(tell me about|what is|what are|side\s*effect|history\s*of|who\s*won|who\s*is|capital\s*of|weather|forecast|explain|के बारे में|क्या है|दुष्प्रभाव|साइड इफेक्ट|इतिहास|माहिती|काय आहे|दुष्परिणाम|मौसम|हवामान)",
            norm,
            re.I,
        )
    )


def _is_dose_taken_claim(text: str) -> bool:
    return bool(
        re.search(
            r"(i\s+have\s+taken\s+my\s+medicine|i\s+took\s+my\s+medicine|मैंने\s*(अपनी\s*)?(दवा|दवाई)\s*(ले\s*ली|खा\s*ली)|मी\s*(माझे\s*)?औषध\s*घेतले)",
            text or "",
            re.I,
        )
    )


def _is_generic_saved_reminder_request(text: str) -> bool:
    return bool(
        re.search(
            r"^\s*(?:remind\s+me\s+to\s+take\s+my\s+medicine[.!?\s]*|मुझे\s*(?:मेरी\s*)?दवाई\s*(?:की\s*)?याद\s*दिलाना[.!?।\s]*|मला\s*(?:माझ्या\s*)?औषधाची\s*आठवण\s*करून\s*द्या[.!?।\s]*)$",
            text or "",
            re.I,
        )
    )


def _is_personal_db_query(text: str) -> Optional[str]:
    """Identify when the user asks about their own stored PostgreSQL records."""
    norm = text.lower()
    if re.search(
        r"(which\s+medicines?\s+should\s+i\s+take\s+today|आज\s*(मुझे\s*)?कौन[-\s]*सी\s*दवाइयाँ\s*(लेनी|खानी)|आज\s*(मी\s*)?कोणती\s*औषधे\s*घ्यायची)",
        norm,
        re.I,
    ):
        return "medicines_today"
    # Medicine DB queries
    if re.search(
        r"((what|which|show|list|check)\s+(are\s+)?(my\s+|the\s+)?medicines|medicines\s+(have\s+i|i\s+have)\s+added|my\s+medicine\s+(reminder|schedule)|what\s+time\s+is\s+my\s+medicine|कौन\s*सी\s*दवाइ|मेरी\s*दवाइ|दवाई\s*का\s*समय|माझी\s*(कोणती\s*)?औषध|औषधाची\s*वेळ)",
        norm,
        re.I,
    ):
        return "medicines"
    # Appointment DB queries
    if re.search(
        r"((what|when|show|list)\s+(is\s+|are\s+)?(my\s+)?(next\s+|upcoming\s+)?appointments?|my\s+doctor\s+visit|अगला\s*(डॉक्टर\s*)?अपॉइंटमेंट|मेरी\s*अपॉइंटमेंट|पुढची\s*(डॉक्टरांची\s*)?भेट|माझ्या\s*भेटी)",
        norm,
        re.I,
    ):
        return "appointments"
    # Task DB queries
    if re.search(
        r"((have\s+i|did\s+i)\s+complete.*tasks?|(what|show|list)\s+(are\s+)?(my\s+)?(today's\s+|pending\s+)?tasks?|आज\s*के\s*काम|मेरे\s*काम|आजची\s*कामे|माझी\s*कामे)",
        norm,
        re.I,
    ):
        return "tasks"
    # Emergency contacts DB queries
    if re.search(
        r"(my\s+emergency\s+contacts?|who\s+are\s+my\s+emergency\s+contacts?|आपातकालीन\s*संपर्क|आपत्कालीन\s*संपर्क)",
        norm,
        re.I,
    ):
        return "emergency_contacts"
    return None


def _looks_like_topic_break(text: str) -> bool:
    norm = text.lower()
    if any(w in norm for w in ("history of", "who won", "capital of", "weather", "forecast", "राजधानी", "मौसम", "हवामान", "इतिहास")):
        return True
    if _is_personal_db_query(text) is not None:
        return True
    return False


def _is_valid_claude_key(api_key: str) -> bool:
    cleaned = (api_key or "").strip()
    if not cleaned or len(cleaned) < 20:
        return False
    lower = cleaned.lower()
    if any(p in lower for p in ("your-", "placeholder", "example", "changeme", "xxx", "test")):
        return False
    return True


def _is_grounded_in_evidence(candidate: str, evidence: str) -> bool:
    """Verify Claude output did not introduce ungrounded numbers or deny provided facts."""
    if not candidate or len(candidate.strip()) < 3:
        return False
    cand_nums = set(re.findall(r"\b\d+(?:\.\d+)?\b", _normalize_digits(candidate)))
    ev_nums = set(re.findall(r"\b\d+(?:\.\d+)?\b", _normalize_digits(evidence)))
    # Allow standard emergency helpline digits (112, 108, 14567, 1930) only if already in evidence
    extra_nums = cand_nums - ev_nums
    if extra_nums:
        return False
    return True


def _call_claude_grounded(
    user: User,
    user_text: str,
    lang: str,
    history: List[Dict[str, str]],
    verified_evidence: str,
) -> Optional[str]:
    """Optionally phrase an already-validated KB/DB evidence answer naturally via Claude."""
    settings = get_settings()
    if not _is_valid_claude_key(settings.claude_api_key):
        return None

    lang_desc = _LANGUAGE_NAMES.get(lang, "English")
    system_prompt = (
        "You are CareVaani, a warm voice companion for elderly Indian users.\n"
        f"MANDATORY LANGUAGE RULE: Respond strictly in {lang_desc} ({lang}).\n"
        "STRICT GROUNDING RULE: Answer ONLY using the VERIFIED EVIDENCE provided below. "
        "Do NOT add outside facts, statistics, dosages, side effects, or claims not explicitly present in VERIFIED EVIDENCE. "
        "Keep the answer concise (1-3 short spoken sentences, no markdown).\n"
        f"USER: {user.full_name}\n"
        f"VERIFIED EVIDENCE: {verified_evidence}"
    )

    messages: List[Dict[str, str]] = []
    for turn in history[-8:]:
        role = "user" if turn.get("sender") == "user" else "assistant"
        content = (turn.get("content") or "").strip()
        if not content:
            continue
        if messages and messages[-1]["role"] == role:
            messages[-1]["content"] += f"\n{content}"
        else:
            messages.append({"role": role, "content": content})

    if messages and messages[-1]["role"] == "user":
        messages[-1]["content"] = user_text
    else:
        messages.append({"role": "user", "content": user_text})

    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": settings.claude_api_key.strip(),
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": "claude-3-5-sonnet-latest",
                    "max_tokens": 280,
                    "system": system_prompt,
                    "messages": messages,
                },
            )
            if resp.status_code == 200:
                data = resp.json()
                blocks = data.get("content") or []
                candidate = " ".join(
                    b.get("text", "").strip() for b in blocks if b.get("type") == "text"
                ).strip()
                if _is_grounded_in_evidence(candidate, verified_evidence):
                    return candidate
                log.warning("Rejected ungrounded Claude candidate; returning verified evidence.")
    except Exception as exc:  # noqa: BLE001
        log.warning("Claude API unavailable (%s); returning verified evidence.", exc)
    return None


class DemoAssistantService:
    """Conversational assistant outside backend/app/engine/ with DB idempotency & strict KB validation."""

    @staticmethod
    def _get_or_create_conversation(
        db: Session, user: User, conversation_id: Optional[int], language: str
    ) -> Conversation:
        if conversation_id:
            conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
            if conv:
                if conv.user_id != user.id:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Not authorized to access this conversation",
                    )
                if conv.language != language:
                    conv.language = language
                return conv
        conv = Conversation(
            user_id=user.id,
            title="CareVaani Companion Conversation",
            language=language,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)
        return conv

    @staticmethod
    def _load_recent_history(db: Session, conversation_id: int, limit: int = 12) -> List[Message]:
        rows = (
            db.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .order_by(Message.id.desc())
            .limit(limit)
            .all()
        )
        rows.reverse()
        return rows

    @staticmethod
    def _extract_meta(messages: List[Message]) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        pending_action = None
        active_topic = None
        for msg in reversed(messages):
            if msg.sender == "assistant" and msg.metadata_json:
                try:
                    meta = json.loads(msg.metadata_json)
                    if pending_action is None and isinstance(meta.get("pending_action"), dict) and meta["pending_action"].get("type"):
                        pending_action = dict(meta["pending_action"])
                    if active_topic is None and meta.get("active_topic"):
                        active_topic = str(meta["active_topic"])
                    if pending_action is not None or active_topic is not None:
                        break
                except Exception:
                    break
        return pending_action, active_topic

    @classmethod
    def has_pending_action(
        cls, db: Session, user_id: int, conversation_id: Optional[int]
    ) -> bool:
        if not conversation_id:
            return False
        conv = (
            db.query(Conversation)
            .filter(Conversation.id == conversation_id, Conversation.user_id == user_id)
            .first()
        )
        if not conv:
            return False
        recent = cls._load_recent_history(db, conv.id, limit=6)
        pending, _ = cls._extract_meta(recent)
        return pending is not None

    @classmethod
    def get_active_topic(
        cls, db: Session, user_id: int, conversation_id: Optional[int]
    ) -> Optional[str]:
        if not conversation_id:
            return None
        conv = (
            db.query(Conversation)
            .filter(Conversation.id == conversation_id, Conversation.user_id == user_id)
            .first()
        )
        if not conv:
            return None
        recent = cls._load_recent_history(db, conv.id, limit=6)
        _, topic = cls._extract_meta(recent)
        return topic

    @classmethod
    def find_existing_by_request_id(
        cls, db: Session, user_id: int, request_id: Optional[str]
    ) -> Optional[AssistantMessageResponse]:
        """Return stored response idempotently when the same request_id arrives again."""
        req_id = (request_id or "").strip()
        if not req_id:
            return None

        candidates = (
            db.query(Message)
            .join(Conversation, Message.conversation_id == Conversation.id)
            .filter(
                Conversation.user_id == user_id,
                Message.sender == "assistant",
                Message.metadata_json.is_not(None),
                Message.metadata_json.contains(req_id),
            )
            .order_by(Message.id.desc())
            .limit(5)
            .all()
        )
        for msg in candidates:
            try:
                meta = json.loads(msg.metadata_json or "{}")
            except Exception:
                continue
            if meta.get("request_id") == req_id:
                return AssistantMessageResponse(
                    request_id=req_id,
                    response_id=meta.get("response_id") or str(msg.id),
                    conversation_id=msg.conversation_id,
                    answer=msg.content,
                    reply_text=msg.content,
                    language=msg.language,
                    knowledge_found=bool(meta.get("knowledge_found", False)),
                    source=meta.get("source"),
                    fallback_used=bool(meta.get("fallback_used", False)),
                    intent=meta.get("intent") or "general",
                    mode=meta.get("mode") or "demo_assistant",
                    is_emergency=bool(msg.is_emergency),
                    requires_confirmation=bool(meta.get("requires_confirmation", False)),
                    suggested_action=meta.get("suggested_action"),
                    action_executed=meta.get("action_executed"),
                    emergency_details=meta.get("emergency_details"),
                    disclaimer=meta.get("disclaimer"),
                )
        return None

    @classmethod
    def save_turn(
        cls,
        db: Session,
        user: User,
        conversation_id: Optional[int],
        language: str,
        user_text: str,
        assistant_text: str,
        is_emergency: bool = False,
        pending_action: Optional[Dict[str, Any]] = None,
        *,
        request_id: Optional[str] = None,
        response_id: Optional[str] = None,
        source: Optional[str] = "speech_engine_local",
        intent: str = "knowledge_base",
        knowledge_found: bool = True,
        fallback_used: bool = False,
        active_topic: Optional[str] = None,
        disclaimer: Optional[str] = None,
    ) -> Tuple[Conversation, str, str]:
        """Persist user and assistant messages for a SpeechEngine-handled turn."""
        conv = cls._get_or_create_conversation(db, user, conversation_id, language)
        req_id = request_id or str(uuid.uuid4())
        resp_id = response_id or str(uuid.uuid4())
        db.add(
            Message(
                conversation_id=conv.id,
                sender="user",
                content=user_text.strip(),
                language=language,
                is_emergency=False,
                metadata_json=json.dumps({"request_id": req_id}, ensure_ascii=False),
            )
        )
        meta: Dict[str, Any] = {
            "request_id": req_id,
            "response_id": resp_id,
            "source": source,
            "intent": intent,
            "knowledge_found": knowledge_found,
            "fallback_used": fallback_used,
            "mode": "demo_assistant",
        }
        if pending_action:
            meta["pending_action"] = pending_action
        if active_topic:
            meta["active_topic"] = active_topic
        if disclaimer:
            meta["disclaimer"] = disclaimer

        db.add(
            Message(
                conversation_id=conv.id,
                sender="assistant",
                content=assistant_text,
                language=language,
                is_emergency=is_emergency,
                metadata_json=json.dumps(meta, ensure_ascii=False),
            )
        )
        db.commit()
        return conv, req_id, resp_id

    @staticmethod
    def _persist_and_return(
        db: Session,
        conv: Conversation,
        lang: str,
        reply: str,
        *,
        request_id: str,
        intent: str,
        knowledge_found: bool,
        source: Optional[str] = "demo_assistant",
        fallback_used: bool = False,
        mode: str = "demo_assistant",
        is_emergency: bool = False,
        requires_confirmation: bool = False,
        suggested_action: Optional[Dict[str, Any]] = None,
        action_executed: Optional[Dict[str, Any]] = None,
        emergency_details: Optional[Dict[str, Any]] = None,
        disclaimer: Optional[str] = None,
        pending_action: Optional[Dict[str, Any]] = None,
        active_topic: Optional[str] = None,
    ) -> AssistantMessageResponse:
        response_id = str(uuid.uuid4())
        meta: Dict[str, Any] = {
            "request_id": request_id,
            "response_id": response_id,
            "intent": intent,
            "knowledge_found": knowledge_found,
            "source": source,
            "fallback_used": fallback_used,
            "mode": mode,
            "requires_confirmation": requires_confirmation,
        }
        if pending_action:
            meta["pending_action"] = pending_action
        if active_topic:
            meta["active_topic"] = active_topic
        if suggested_action:
            meta["suggested_action"] = suggested_action
        if action_executed:
            meta["action_executed"] = action_executed
        if emergency_details:
            meta["emergency_details"] = emergency_details
        if disclaimer:
            meta["disclaimer"] = disclaimer

        db.add(
            Message(
                conversation_id=conv.id,
                sender="assistant",
                content=reply,
                language=lang,
                is_emergency=is_emergency,
                metadata_json=json.dumps(meta, ensure_ascii=False),
            )
        )
        db.commit()
        return AssistantMessageResponse(
            request_id=request_id,
            response_id=response_id,
            conversation_id=conv.id,
            answer=reply,
            reply_text=reply,
            language=lang,
            knowledge_found=knowledge_found,
            source=source,
            fallback_used=fallback_used,
            intent=intent,
            mode=mode,
            is_emergency=is_emergency,
            requires_confirmation=requires_confirmation,
            suggested_action=suggested_action,
            action_executed=action_executed,
            emergency_details=emergency_details,
            disclaimer=disclaimer,
        )

    @staticmethod
    def _prompt_for_medicine_slot(slot: Dict[str, Any], lang: str) -> Tuple[str, bool, Dict[str, Any]]:
        name = slot.get("name")
        dosage = slot.get("dosage")
        time_of_day = slot.get("time_of_day")
        freq = slot.get("frequency") or "daily"

        if not name:
            if lang == "hi-IN":
                return "ज़रूर! किस दवाई की याद दिलानी है?", True, slot
            if lang == "mr-IN":
                return "नक्की! कोणत्या औषधाची आठवण करून द्यायची आहे?", True, slot
            return "Sure! Which medicine would you like me to remind you about?", True, slot

        if not dosage:
            if lang == "hi-IN":
                return f"ठीक है। {name} की कितनी खुराक लेनी है?", True, slot
            if lang == "mr-IN":
                return f"ठीक आहे. {name} चा किती डोस घ्यायचा आहे?", True, slot
            return (
                f"Got it, {name}. What exact dosage should I set (for your safety I never guess dosage, e.g., 1 tablet or 5 mg)?",
                True,
                slot,
            )

        if not time_of_day:
            if lang == "hi-IN":
                return f"ठीक है। {name} ({dosage}) किस समय याद दिलानी है?", True, slot
            if lang == "mr-IN":
                return f"ठीक आहे. {name} ({dosage}) कोणत्या वेळी आठवण करून द्यायची आहे?", True, slot
            return f"Okay, what time should I remind you to take {name} ({dosage})?", True, slot

        slot["awaiting_confirmation"] = True
        spoken_time = _format_time_spoken(time_of_day, lang)
        if lang == "hi-IN":
            freq_text = "रोज" if freq == "daily" else ("दिन में दो बार" if freq == "twice_daily" else "साप्ताहिक")
            reply = f"क्या मैं आपको {freq_text} {spoken_time} {name} की {dosage} लेने की याद दिलाऊँ?"
        elif lang == "mr-IN":
            freq_text = "दररोज" if freq == "daily" else ("दिवसातून दोनदा" if freq == "twice_daily" else "आठवड्यातून एकदा")
            reply = f"मी तुम्हाला {freq_text} {spoken_time} {name} ({dosage}) घेण्याची आठवण करून देऊ का?"
        else:
            freq_text = "every day" if freq == "daily" else freq.replace("_", " ")
            reply = f"Shall I save a {freq_text} reminder for {name} ({dosage}) at {spoken_time}? Please say yes to confirm."
        return reply, True, slot

    @classmethod
    def _handle_pending_action(
        cls,
        db: Session,
        user: User,
        conv: Conversation,
        lang: str,
        user_text: str,
        pending: Dict[str, Any],
        request_id: str,
    ) -> Optional[AssistantMessageResponse]:
        ptype = pending.get("type")

        if _is_negative(user_text):
            if lang == "hi-IN":
                reply = "ठीक है, मैंने इसे रद्द कर दिया है और कुछ भी सहेजा नहीं गया है। बताइए, आगे क्या मदद करूँ?"
            elif lang == "mr-IN":
                reply = "ठीक आहे, मी हे रद्द केले आहे आणि काहीही जतन केलेले नाही. सांगा, पुढे काय मदत करू?"
            else:
                reply = "Okay, I cancelled that and did not save anything. How else can I help?"
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="action_cancelled", knowledge_found=True, source="app_action:cancelled",
            )

        if ptype == "confirm_dose_taken":
            if _is_affirmative(user_text):
                active_meds = [m for m in medicine_service.list_medicines(db, user.id) if m.is_active]
                if active_meds:
                    target_med = active_meds[0]
                    sched_id = target_med.schedules[0].id if target_med.schedules else None
                    medicine_service.confirm_dose(
                        db,
                        user.id,
                        target_med.id,
                        DoseConfirmRequest(
                            schedule_id=sched_id,
                            confirmed_by_user=True,
                            notes="Confirmed by user via voice assistant",
                        ),
                    )
                    if lang == "hi-IN":
                        reply = f"ठीक है, मैंने आपकी {target_med.name} ({target_med.dosage}) की खुराक ली गई के रूप में दर्ज कर ली है।"
                    elif lang == "mr-IN":
                        reply = f"ठीक आहे, मी तुमच्या {target_med.name} ({target_med.dosage}) औषधाची मात्रा घेतल्याची नोंद केली आहे."
                    else:
                        reply = f"Recorded! I have marked your {target_med.name} ({target_med.dosage}) dose as taken."
                    return cls._persist_and_return(
                        db, conv, lang, reply,
                        request_id=request_id, intent="dose_confirmed", knowledge_found=True,
                        source=f"app_db:medicines:{target_med.id}",
                        action_executed={"type": "dose_confirmed", "medicine_id": target_med.id},
                    )
                reply = (
                    "आपके खाते में अभी कोई निर्धारित दवा सहेजी नहीं गई है।" if lang == "hi-IN"
                    else ("तुमच्या खात्यात सध्या कोणतेही औषध वेळापत्रक जतन केलेले नाही." if lang == "mr-IN"
                          else "You do not have an active scheduled medicine saved yet.")
                )
                return cls._persist_and_return(
                    db, conv, lang, reply,
                    request_id=request_id, intent="dose_confirm_no_medicine", knowledge_found=True,
                    source="app_db:medicines",
                )
            reply = (
                "क्या आप चाहेंगे कि मैं इस निर्धारित खुराक को ली गई दवा के रूप में दर्ज करूँ? कृपया हाँ या नहीं बोलें।" if lang == "hi-IN"
                else ("ही औषधाची निर्धारित मात्रा घेतल्याची नोंद करू का? कृपया हो किंवा नाही म्हणा." if lang == "mr-IN"
                      else "Would you like me to mark this scheduled dose as taken? Please say yes or no.")
            )
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="dose_taken_confirm_prompt", knowledge_found=True,
                source="app_action:dose_confirm", requires_confirmation=True, pending_action=pending,
            )

        if ptype == "confirm_saved_medicine_reminder":
            if _is_affirmative(user_text):
                active_meds = [m for m in medicine_service.list_medicines(db, user.id) if m.is_active]
                if active_meds:
                    target_med = active_meds[0]
                    if target_med.schedules:
                        updated_scheds = [
                            MedicineScheduleCreate(
                                time_of_day=s.time_of_day,
                                frequency=s.frequency,
                                days_of_week=s.days_of_week,
                                reminder_enabled=True,
                            )
                            for s in target_med.schedules
                        ]
                        medicine_service.update_medicine(
                            db, user.id, target_med.id, MedicineUpdate(schedules=updated_scheds)
                        )
                        try:
                            from app.services.proactive_sync import sync_user_proactive
                            sync_user_proactive(db, user.id)
                        except Exception:
                            pass
                        spoken_t = _format_time_spoken(target_med.schedules[0].time_of_day, lang)
                        if lang == "hi-IN":
                            reply = f"ठीक है, {target_med.name} के लिए {spoken_t} का रिमाइंडर सेट कर दिया गया है।"
                        elif lang == "mr-IN":
                            reply = f"ठीक आहे, {target_med.name} साठी {spoken_t} चा रिमाइंडर सेट केला आहे."
                        else:
                            reply = f"All set! Your reminder for {target_med.name} is active for {spoken_t}."
                        return cls._persist_and_return(
                            db, conv, lang, reply,
                            request_id=request_id, intent="medicine_reminder_enabled", knowledge_found=True,
                            source=f"app_db:medicines:{target_med.id}",
                            action_executed={"type": "medicine_reminder_enabled", "medicine_id": target_med.id},
                        )
                # No saved medicines yet -> ask which medicine to add
                slot = {"type": "medicine_create", "name": None, "dosage": None, "time_of_day": None, "frequency": "daily", "awaiting_confirmation": False}
                reply, req_conf, updated = cls._prompt_for_medicine_slot(slot, lang)
                return cls._persist_and_return(
                    db, conv, lang, reply,
                    request_id=request_id, intent="medicine_reminder_slot", knowledge_found=True,
                    source="app_action:medicine_slot", requires_confirmation=req_conf, pending_action=updated,
                )
            reply = (
                "क्या आप निर्धारित समय पर रिमाइंडर सेट करना चाहते हैं? कृपया हाँ या नहीं बताएं।" if lang == "hi-IN"
                else ("तुम्हाला ठरलेल्या वेळी रिमाइंडर सेट करायचा आहे का? कृपया हो किंवा नाही सांगा." if lang == "mr-IN"
                      else "Would you like me to set a reminder for the scheduled time? Please say yes or no.")
            )
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="medicine_saved_reminder_offer", knowledge_found=True,
                source="app_action:medicine_saved_reminder", requires_confirmation=True, pending_action=pending,
            )

        if ptype == "medicine_create":
            if pending.get("awaiting_confirmation"):
                if _is_affirmative(user_text):
                    # Guard against duplicate medicine creation
                    existing_meds = medicine_service.list_medicines(db, user.id)
                    dup = next(
                        (
                            m
                            for m in existing_meds
                            if m.is_active
                            and m.name.lower() == pending["name"].strip().lower()
                            and m.dosage.lower() == pending["dosage"].strip().lower()
                            and any(s.time_of_day == pending["time_of_day"] for s in m.schedules)
                        ),
                        None,
                    )
                    spoken_time = _format_time_spoken(pending["time_of_day"], lang)
                    if dup:
                        if lang == "hi-IN":
                            reply = f"आपकी दवाई {dup.name} ({dup.dosage}) {spoken_time} पहले से सहेजी हुई है।"
                        elif lang == "mr-IN":
                            reply = f"तुमचे {dup.name} ({dup.dosage}) औषध {spoken_time} साठी आधीच जतन केलेले आहे."
                        else:
                            reply = f"Your reminder for {dup.name} ({dup.dosage}) at {spoken_time} is already saved."
                        return cls._persist_and_return(
                            db, conv, lang, reply,
                            request_id=request_id, intent="medicine_reminder_duplicate", knowledge_found=True,
                            source=f"app_db:medicines:{dup.id}",
                            action_executed={"type": "medicine_already_exists", "medicine_id": dup.id},
                        )

                    med = medicine_service.create_medicine(
                        db,
                        user.id,
                        MedicineCreate(
                            name=pending["name"],
                            dosage=pending["dosage"],
                            schedules=[
                                MedicineScheduleCreate(
                                    time_of_day=pending["time_of_day"],
                                    frequency=pending.get("frequency") or "daily",
                                    reminder_enabled=True,
                                )
                            ],
                        ),
                    )
                    try:
                        from app.services.proactive_sync import sync_user_proactive
                        sync_user_proactive(db, user.id)
                    except Exception:
                        pass

                    if lang == "hi-IN":
                        reply = f"ठीक है, आपकी दवाई {med.name} ({med.dosage}) की {spoken_time} याद दिलाने का समय सेव कर दिया गया है।"
                    elif lang == "mr-IN":
                        reply = f"ठीक आहे, तुमच्या {med.name} ({med.dosage}) औषधाची {spoken_time} ची आठवण जतन केली आहे."
                    else:
                        reply = f"Saved! I will remind you to take {med.name} ({med.dosage}) at {spoken_time}."
                    return cls._persist_and_return(
                        db, conv, lang, reply,
                        request_id=request_id, intent="medicine_reminder_saved", knowledge_found=True,
                        source=f"app_db:medicines:{med.id}",
                        action_executed={"type": "medicine_created", "medicine_id": med.id},
                    )

                new_time = _parse_time_of_day(user_text)
                new_dosage = _extract_dosage(user_text, is_followup=True)
                if new_time:
                    pending["time_of_day"] = new_time
                if new_dosage:
                    pending["dosage"] = new_dosage
                reply, req_conf, updated = cls._prompt_for_medicine_slot(pending, lang)
                return cls._persist_and_return(
                    db, conv, lang, reply,
                    request_id=request_id, intent="medicine_reminder_confirm", knowledge_found=True,
                    source="app_action:medicine_slot", requires_confirmation=req_conf, pending_action=updated,
                )

            if not pending.get("name"):
                name = _extract_medicine_name(user_text, is_followup=True)
                if name:
                    pending["name"] = name
            if not pending.get("dosage"):
                dosage = _extract_dosage(user_text, is_followup=True)
                if dosage:
                    pending["dosage"] = dosage
            if not pending.get("time_of_day"):
                tod = _parse_time_of_day(user_text)
                if tod:
                    pending["time_of_day"] = tod

            reply, req_conf, updated = cls._prompt_for_medicine_slot(pending, lang)
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="medicine_reminder_slot", knowledge_found=True,
                source="app_action:medicine_slot", requires_confirmation=req_conf,
                suggested_action={
                    "type": "medicine_confirmation_needed",
                    "collected": {k: updated.get(k) for k in ("name", "dosage", "time_of_day", "frequency")},
                },
                pending_action=updated,
            )

        if ptype == "medicine_update":
            new_time = _parse_time_of_day(user_text)
            if not new_time:
                if lang == "hi-IN":
                    reply = "कृपया नया समय बताएं, जैसे सुबह 9 बजे या रात 8 बजे।"
                elif lang == "mr-IN":
                    reply = "कृपया नवीन वेळ सांगा, जसे की सकाळी 9 वाजता किंवा रात्री 8 वाजता."
                else:
                    reply = "Please tell me the new reminder time, such as 9:00 AM."
                return cls._persist_and_return(
                    db, conv, lang, reply,
                    request_id=request_id, intent="medicine_reminder_update", knowledge_found=True,
                    source="app_action:medicine_update", pending_action=pending,
                )

            med = medicine_service.get_medicine_for_user(db, pending["medicine_id"], user.id)
            freq = med.schedules[0].frequency if med.schedules else "daily"
            medicine_service.update_medicine(
                db, user.id, med.id,
                MedicineUpdate(schedules=[MedicineScheduleCreate(time_of_day=new_time, frequency=freq, reminder_enabled=True)]),
            )
            try:
                from app.services.proactive_sync import sync_user_proactive
                sync_user_proactive(db, user.id)
            except Exception:
                pass
            spoken = _format_time_spoken(new_time, lang)
            if lang == "hi-IN":
                reply = f"ठीक है, {med.name} का समय बदलकर {spoken} कर दिया गया है।"
            elif lang == "mr-IN":
                reply = f"ठीक आहे, {med.name} ची वेळ बदलून {spoken} केली आहे."
            else:
                reply = f"Updated {med.name} reminder time to {spoken}."
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="medicine_reminder_updated", knowledge_found=True,
                source=f"app_db:medicines:{med.id}",
                action_executed={"type": "medicine_updated", "medicine_id": med.id, "time_of_day": new_time},
            )

        if ptype == "appointment_create":
            tod = _parse_time_of_day(user_text) or pending.get("time_of_day")
            offset = _parse_date_offset(user_text)
            if offset is not None:
                pending["date_offset_days"] = offset
            if not tod:
                if lang == "hi-IN":
                    reply = "कृपया डॉक्टर के पास जाने का समय बताएं, जैसे सुबह 10 बजे।"
                elif lang == "mr-IN":
                    reply = "कृपया डॉक्टरांकडे जाण्याची वेळ सांगा, जसे की सकाळी 10 वाजता."
                else:
                    reply = "What time is your doctor appointment?"
                return cls._persist_and_return(
                    db, conv, lang, reply,
                    request_id=request_id, intent="appointment_slot", knowledge_found=True,
                    source="app_action:appointment_slot", pending_action=pending,
                )

            days = int(pending.get("date_offset_days") or 1)
            target_date = (datetime.now(timezone.utc) + timedelta(days=days)).date()
            hh, mm = [int(x) for x in tod.split(":")]
            appt_dt = datetime(target_date.year, target_date.month, target_date.day, hh, mm, tzinfo=timezone.utc)
            title = pending.get("title") or (
                "डॉक्टर अपॉइंटमेंट" if lang == "hi-IN" else ("डॉक्टरांची भेट" if lang == "mr-IN" else "Doctor Appointment")
            )
            # Duplicate appointment check
            existing_appts = appointment_service.list_appointments(db, user.id, status_filter="upcoming")
            dup_appt = next(
                (a for a in existing_appts if a.title.lower() == title.lower() and abs((a.appointment_at.replace(tzinfo=timezone.utc) - appt_dt).total_seconds()) < 60),
                None,
            )
            spoken_time = _format_time_spoken(tod, lang)
            if dup_appt:
                reply = (
                    f"यह डॉक्टर अपॉइंटमेंट पहले से {spoken_time} के लिए सहेजी हुई है।" if lang == "hi-IN"
                    else (f"ही डॉक्टरांची भेट {spoken_time} साठी आधीच जतन केलेली आहे." if lang == "mr-IN"
                          else f"Your doctor appointment at {spoken_time} is already saved.")
                )
                return cls._persist_and_return(
                    db, conv, lang, reply,
                    request_id=request_id, intent="appointment_duplicate", knowledge_found=True,
                    source=f"app_db:appointments:{dup_appt.id}",
                    action_executed={"type": "appointment_already_exists", "appointment_id": dup_appt.id},
                )

            appt = appointment_service.create_appointment(
                db, user.id, AppointmentCreate(title=title, appointment_at=appt_dt, reminder_at=appt_dt)
            )
            try:
                from app.services.proactive_sync import sync_user_proactive
                sync_user_proactive(db, user.id)
            except Exception:
                pass
            if lang == "hi-IN":
                day_word = "आज" if days == 0 else ("कल" if days == 1 else "परसों")
                reply = f"ठीक है, मैंने {day_word} {spoken_time} के लिए आपकी डॉक्टर अपॉइंटमेंट सहेज ली है।"
            elif lang == "mr-IN":
                day_word = "आज" if days == 0 else ("उद्या" if days == 1 else "परवा")
                reply = f"ठीक आहे, मी {day_word} {spoken_time} साठी तुमची डॉक्टरांची भेट जतन केली आहे."
            else:
                day_word = "today" if days == 0 else ("tomorrow" if days == 1 else target_date.isoformat())
                reply = f"Got it! I saved your doctor appointment for {day_word} at {spoken_time}."
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="appointment_created", knowledge_found=True,
                source=f"app_db:appointments:{appt.id}",
                action_executed={"type": "appointment_created", "appointment_id": appt.id},
            )

        if ptype == "task_create":
            title = _strip_punct(user_text)
            if not title:
                reply = (
                    "कृपया बताएं कि कौन सा काम जोड़ना है?" if lang == "hi-IN"
                    else ("कृपया सांगा कोणते काम जोडायचे आहे?" if lang == "mr-IN" else "What task would you like me to add?")
                )
                return cls._persist_and_return(
                    db, conv, lang, reply,
                    request_id=request_id, intent="task_slot", knowledge_found=True,
                    source="app_action:task_slot", pending_action=pending,
                )
            existing_tasks = task_service.list_tasks(db, user.id, status_filter="pending")
            dup_task = next((t for t in existing_tasks if t.title.lower() == title.lower()), None)
            if dup_task:
                reply = (
                    f"'{dup_task.title}' काम पहले से सूची में है।" if lang == "hi-IN"
                    else (f"'{dup_task.title}' हे काम आधीच यादीत आहे." if lang == "mr-IN" else f"Task '{dup_task.title}' is already on your list.")
                )
                return cls._persist_and_return(
                    db, conv, lang, reply,
                    request_id=request_id, intent="task_duplicate", knowledge_found=True,
                    source=f"app_db:tasks:{dup_task.id}",
                    action_executed={"type": "task_already_exists", "task_id": dup_task.id},
                )
            task = task_service.create_task(db, user.id, TaskCreate(title=title))
            if lang == "hi-IN":
                reply = f"ठीक है, मैंने आपका काम '{task.title}' सहेज लिया है।"
            elif lang == "mr-IN":
                reply = f"ठीक आहे, मी '{task.title}' हे काम जतन केले आहे."
            else:
                reply = f"Saved your task: '{task.title}'."
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="task_created", knowledge_found=True,
                source=f"app_db:tasks:{task.id}",
                action_executed={"type": "task_created", "task_id": task.id},
            )

        return None

    @classmethod
    def _handle_personal_db_query(
        cls, db: Session, user: User, conv: Conversation, lang: str, db_kind: str, request_id: str
    ) -> AssistantMessageResponse:
        if db_kind in ("medicines", "medicines_today"):
            meds = medicine_service.list_medicines(db, user.id)
            active = [m for m in meds if m.is_active]
            if db_kind == "medicines_today":
                if lang == "hi-IN":
                    lead = "मैं आपकी सेव की गई दवाइयों की समय-सारणी देखकर बता सकती हूँ कि आज कौन-सी दवाइयाँ निर्धारित हैं।"
                    if active:
                        summary = ", ".join(
                            f"{m.name} ({m.dosage}" + (f", {m.schedules[0].time_of_day} बजे" if m.schedules else "") + ")"
                            for m in active[:6]
                        )
                        reply = f"{lead} आज की सक्रिय दवाइयाँ: {summary}।"
                    else:
                        reply = lead
                elif lang == "mr-IN":
                    lead = "मी तुमच्या सेव केलेल्या औषधांच्या वेळापत्रकानुसार आज कोणती औषधे ठरलेली आहेत ते सांगू शकते।"
                    if active:
                        summary = ", ".join(
                            f"{m.name} ({m.dosage}" + (f", {m.schedules[0].time_of_day} वाजता" if m.schedules else "") + ")"
                            for m in active[:6]
                        )
                        reply = f"{lead} आजची सक्रिय औषधे: {summary}."
                    else:
                        reply = lead
                else:
                    lead = "I can check your saved medicine schedule and tell you which medicines are scheduled for today."
                    if active:
                        summary = ", ".join(
                            f"{m.name} ({m.dosage}" + (f" at {m.schedules[0].time_of_day}" if m.schedules else "") + ")"
                            for m in active[:6]
                        )
                        reply = f"{lead} Today's active medicines: {summary}."
                    else:
                        reply = lead
                return cls._persist_and_return(
                    db, conv, lang, reply,
                    request_id=request_id, intent="medicine_schedule_today_check", knowledge_found=True, source="app_db:medicines",
                )

            if active:
                if lang == "hi-IN":
                    summary = ", ".join(
                        f"{m.name} ({m.dosage}" + (f", {m.schedules[0].time_of_day} बजे" if m.schedules else "") + ")"
                        for m in active[:6]
                    )
                    reply = f"आपकी सहेजी गई दवाइयाँ हैं: {summary}।"
                elif lang == "mr-IN":
                    summary = ", ".join(
                        f"{m.name} ({m.dosage}" + (f", {m.schedules[0].time_of_day} वाजता" if m.schedules else "") + ")"
                        for m in active[:6]
                    )
                    reply = f"तुम्ही जोडलेली सक्रिय औषधे आहेत: {summary}."
                else:
                    summary = ", ".join(
                        f"{m.name} ({m.dosage}" + (f" at {m.schedules[0].time_of_day}" if m.schedules else "") + ")"
                        for m in active[:6]
                    )
                    reply = f"Your saved active medicines are: {summary}."
            else:
                if lang == "hi-IN":
                    reply = "आपके खाते में अभी कोई दवाई सहेजी हुई नहीं है।"
                elif lang == "mr-IN":
                    reply = "तुमच्या खात्यात सध्या कोणतेही औषध जोडलेले नाही."
                else:
                    reply = "You have not added any active medicines yet."
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="db_medicines_lookup", knowledge_found=True, source="app_db:medicines",
            )

        if db_kind == "appointments":
            appts = appointment_service.list_appointments(db, user.id, status_filter="upcoming")
            if appts:
                nxt = appts[0]
                dt_str = nxt.appointment_at.strftime("%Y-%m-%d %H:%M")
                doc = f" ({nxt.doctor_name})" if nxt.doctor_name else ""
                if lang == "hi-IN":
                    reply = f"आपकी अगली अपॉइंटमेंट '{nxt.title}'{doc} {dt_str} को है।"
                elif lang == "mr-IN":
                    reply = f"तुमची पुढची डॉक्टरांची भेट '{nxt.title}'{doc} {dt_str} रोजी आहे."
                else:
                    reply = f"Your next upcoming appointment is '{nxt.title}'{doc} on {dt_str}."
            else:
                if lang == "hi-IN":
                    reply = "आपकी अभी कोई आने वाली डॉक्टर अपॉइंटमेंट दर्ज नहीं है।"
                elif lang == "mr-IN":
                    reply = "तुमची सध्या कोणतीही येणारी डॉक्टरांची भेट नोंदवलेली नाही."
                else:
                    reply = "You have no upcoming appointments scheduled right now."
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="db_appointments_lookup", knowledge_found=True, source="app_db:appointments",
            )

        if db_kind == "tasks":
            all_tasks = task_service.list_tasks(db, user.id)
            done_count = sum(1 for t in all_tasks if t.status == "completed")
            pending_titles = [t.title for t in all_tasks if t.status == "pending"]
            if not all_tasks:
                reply = (
                    "आपकी सूची में अभी कोई काम दर्ज नहीं है।" if lang == "hi-IN"
                    else ("तुमच्या यादीत सध्या कोणतेही काम नोंदवलेले नाही." if lang == "mr-IN" else "You have no tasks saved yet.")
                )
            elif not pending_titles:
                reply = (
                    f"शाबाश! आपने अपने सभी {done_count} काम पूरे कर लिए हैं।" if lang == "hi-IN"
                    else (f"छान! तुमची सर्व {done_count} कामे पूर्ण झाली आहेत." if lang == "mr-IN" else f"Great job! You have completed all {done_count} of your tasks.")
                )
            else:
                pending_str = ", ".join(pending_titles[:4])
                if lang == "hi-IN":
                    reply = f"आपके {done_count} काम पूरे हो चुके हैं और {len(pending_titles)} काम बाकी हैं: {pending_str}।"
                elif lang == "mr-IN":
                    reply = f"तुमची {done_count} कामे पूर्ण झाली आहेत आणि {len(pending_titles)} कामे बाकी आहेत: {pending_str}."
                else:
                    reply = f"You have completed {done_count} task(s), and {len(pending_titles)} pending: {pending_str}."
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="db_tasks_lookup", knowledge_found=True, source="app_db:tasks",
            )

        contacts = emergency_service.list_emergency_contacts(db, user.id)
        if contacts:
            summary = ", ".join(f"{c.name} ({c.relationship_label}: {c.phone})" for c in contacts[:4])
            reply = (
                f"आपके आपातकालीन संपर्क हैं: {summary}।" if lang == "hi-IN"
                else (f"तुमचे आपत्कालीन संपर्क आहेत: {summary}." if lang == "mr-IN" else f"Your saved emergency contacts are: {summary}.")
            )
        else:
            reply = (
                "अभी कोई आपातकालीन संपर्क जोड़ा नहीं गया है।" if lang == "hi-IN"
                else ("सध्या कोणताही आपत्कालीन संपर्क जोडलेला नाही." if lang == "mr-IN" else "No emergency contacts are added yet.")
            )
        return cls._persist_and_return(
            db, conv, lang, reply,
            request_id=request_id, intent="db_emergency_contacts_lookup", knowledge_found=True, source="app_db:emergency_contacts",
        )

    @classmethod
    def process_message(
        cls, db: Session, user: User, payload: AssistantMessageRequest
    ) -> AssistantMessageResponse:
        if payload.user_id is not None and payload.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access another user's assistant session",
            )

        request_id = (payload.request_id or "").strip() or str(uuid.uuid4())
        existing = cls.find_existing_by_request_id(db, user.id, request_id)
        if existing is not None:
            return existing

        lang = payload.language
        conv = cls._get_or_create_conversation(db, user, payload.conversation_id, lang)
        prior_db_messages = cls._load_recent_history(db, conv.id, limit=12)
        pending_action, active_topic = cls._extract_meta(prior_db_messages)

        user_text = payload.text.strip()
        normalized = user_text.lower()

        db.add(
            Message(
                conversation_id=conv.id,
                sender="user",
                content=user_text,
                language=lang,
                is_emergency=False,
                metadata_json=json.dumps({"request_id": request_id}, ensure_ascii=False),
            )
        )
        db.flush()

        # 1. Safety-critical emergency bypass (completely independent of KB & AI)
        matched_emergency = emergency_service.detect_basic_emergency_phrase(normalized)
        if matched_emergency:
            alert, contacts, is_simulated, label = emergency_service.trigger_emergency_sos(
                db,
                user,
                EmergencyTriggerRequest(
                    reason=f"Emergency phrase detected in companion: '{user_text}'",
                    trigger_phrase=matched_emergency,
                ),
            )
            if lang == "hi-IN":
                reply = (
                    "आपातकालीन सहायता सक्रिय! कृपया शांत रहें और तुरंत 112 पर कॉल करें। "
                    "आपके पंजीकृत परिवारिक संपर्क की सूचना दर्ज कर ली गई है।"
                )
            elif lang == "mr-IN":
                reply = (
                    "आणीबाणी मदत सुरू केली आहे! कृपया शांत राहा आणि ताबडतोब 112 वर कॉल करा. "
                    "तुमच्या कुटुंबातील नोंदणीकृत संपर्काला सूचना नोंदवली आहे."
                )
            else:
                reply = f"Emergency guidance activated! Please stay calm and call 112 immediately. {label}"

            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="emergency_sos", knowledge_found=True,
                source="safety:emergency_sos", is_emergency=True,
                emergency_details={
                    "alert_id": alert.id,
                    "emergency_number": "112",
                    "instructions": emergency_service.EMERGENCY_INSTRUCTIONS,
                    "notification_label": label,
                    "is_simulated": is_simulated,
                    "contacts_notified": contacts,
                },
            )

        # 2. Continue active multi-turn slot flow unless topic clearly switched
        if pending_action and not _looks_like_topic_break(user_text):
            handled = cls._handle_pending_action(db, user, conv, lang, user_text, pending_action, request_id)
            if handled is not None:
                return handled

        # 3. Authorized user Application Database queries (strictly separated from KB)
        db_kind = _is_personal_db_query(user_text)
        if db_kind:
            return cls._handle_personal_db_query(db, user, conv, lang, db_kind, request_id)

        # 3b. Explicit dose-taken prompt (never auto-marks as taken)
        if _is_dose_taken_claim(user_text):
            if lang == "hi-IN":
                reply = "पुष्टि करने के लिए धन्यवाद। क्या आप चाहेंगे कि मैं इस निर्धारित खुराक को ली गई दवा के रूप में दर्ज करूँ?"
            elif lang == "mr-IN":
                reply = "पुष्टी केल्याबद्दल धन्यवाद. ही औषधाची निर्धारित मात्रा घेतल्याची नोंद करू का?"
            else:
                reply = "Thank you for confirming. Would you like me to mark this scheduled dose as taken?"
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="dose_taken_confirm_prompt", knowledge_found=True,
                source="app_action:dose_confirm", requires_confirmation=True,
                pending_action={"type": "confirm_dose_taken"},
            )

        # 3c. Saved-schedule reminder offer for generic "Remind me to take my medicine."
        if _is_generic_saved_reminder_request(user_text):
            if lang == "hi-IN":
                reply = "ज़रूर। मुझे आपकी सेव की गई दवा की समय-सारणी मिल गई है। क्या आप निर्धारित समय पर रिमाइंडर सेट करना चाहते हैं?"
            elif lang == "mr-IN":
                reply = "नक्कीच. मला तुमचे सेव केलेले औषधांचे वेळापत्रक मिळाले आहे. तुम्हाला ठरलेल्या वेळी रिमाइंडर सेट करायचा आहे का?"
            else:
                reply = "Certainly. I found your saved medicine schedule. Would you like me to set a reminder for the scheduled time?"
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="medicine_saved_reminder_offer", knowledge_found=True,
                source="app_db:medicines", requires_confirmation=True,
                pending_action={"type": "confirm_saved_medicine_reminder"},
            )

        # 4. Modify previously created medicine reminder ("उसका समय बदल दो", "change time")
        if any(w in normalized for w in MODIFY_KEYWORDS) and (
            any(w in normalized for w in ("time", "समय", "वेळ", "reminder", "याद", "आठवण", "उसका", "तिची", "त्याची", "its"))
            or any(k in normalized for k in MEDICINE_KEYWORDS)
        ):
            meds = medicine_service.list_medicines(db, user.id)
            if meds:
                target_med = meds[0]
                new_time = _parse_time_of_day(user_text)
                if new_time:
                    freq = target_med.schedules[0].frequency if target_med.schedules else "daily"
                    medicine_service.update_medicine(
                        db, user.id, target_med.id,
                        MedicineUpdate(schedules=[MedicineScheduleCreate(time_of_day=new_time, frequency=freq, reminder_enabled=True)]),
                    )
                    spoken = _format_time_spoken(new_time, lang)
                    if lang == "hi-IN":
                        reply = f"ठीक है, {target_med.name} का समय बदलकर {spoken} कर दिया गया है।"
                    elif lang == "mr-IN":
                        reply = f"ठीक आहे, {target_med.name} ची वेळ बदलून {spoken} केली आहे."
                    else:
                        reply = f"Updated {target_med.name} reminder time to {spoken}."
                    return cls._persist_and_return(
                        db, conv, lang, reply,
                        request_id=request_id, intent="medicine_reminder_updated", knowledge_found=True,
                        source=f"app_db:medicines:{target_med.id}",
                        action_executed={"type": "medicine_updated", "medicine_id": target_med.id},
                    )
                reply = (
                    f"आप {target_med.name} का नया समय क्या रखना चाहते हैं?" if lang == "hi-IN"
                    else (f"तुम्हाला {target_med.name} ची नवीन वेळ कोणती ठेवायची आहे?" if lang == "mr-IN"
                          else f"What new time would you like for {target_med.name}?")
                )
                return cls._persist_and_return(
                    db, conv, lang, reply,
                    request_id=request_id, intent="medicine_reminder_update", knowledge_found=True,
                    source="app_action:medicine_update",
                    pending_action={"type": "medicine_update", "medicine_id": target_med.id},
                )

        # 5. Reminder creation flows (skip if user asked an informational question like "Tell me about Amlodipine medicine")
        if not _is_informational_question(user_text) and (
            any(k in normalized for k in MEDICINE_KEYWORDS)
            or (
                any(w in normalized for w in ("याद", "आठवण", "remind", "reminder"))
                and not any(w in normalized for w in APPOINTMENT_KEYWORDS)
                and not any(w in normalized for w in TASK_KEYWORDS)
            )
        ):
            med_name = _extract_medicine_name(user_text, is_followup=False)
            if not med_name and any(w in normalized for w in ("वही दवाई", "same medicine", "that medicine", "तेच औषध")):
                meds = medicine_service.list_medicines(db, user.id)
                if meds:
                    med_name = meds[0].name

            slot = {
                "type": "medicine_create",
                "name": med_name,
                "dosage": _extract_dosage(user_text, is_followup=False),
                "time_of_day": _parse_time_of_day(user_text),
                "frequency": _parse_frequency(user_text),
                "awaiting_confirmation": False,
            }
            reply, req_conf, updated = cls._prompt_for_medicine_slot(slot, lang)
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="medicine_reminder_slot", knowledge_found=True,
                source="app_action:medicine_slot", requires_confirmation=req_conf,
                suggested_action={
                    "type": "medicine_confirmation_needed",
                    "required_fields": ["name", "dosage", "date_or_frequency", "time_of_day"],
                    "raw_request": user_text,
                },
                pending_action=updated,
            )

        # 6. Appointment scheduling
        if any(w in normalized for w in APPOINTMENT_KEYWORDS) and (
            _parse_date_offset(user_text) is not None
            or _parse_time_of_day(user_text) is not None
            or any(w in normalized for w in ("जाना है", "जायचे", "book", "schedule", "add", "set", "जाऊ", "भेटायचे"))
        ):
            offset = _parse_date_offset(user_text)
            tod = _parse_time_of_day(user_text)
            days = 1 if offset is None else offset
            if tod:
                target_date = (datetime.now(timezone.utc) + timedelta(days=days)).date()
                hh, mm = [int(x) for x in tod.split(":")]
                appt_dt = datetime(target_date.year, target_date.month, target_date.day, hh, mm, tzinfo=timezone.utc)
                title = "डॉक्टर अपॉइंटमेंट" if lang == "hi-IN" else ("डॉक्टरांची भेट" if lang == "mr-IN" else "Doctor Appointment")
                appt = appointment_service.create_appointment(
                    db, user.id, AppointmentCreate(title=title, appointment_at=appt_dt, reminder_at=appt_dt)
                )
                spoken_time = _format_time_spoken(tod, lang)
                if lang == "hi-IN":
                    day_word = "आज" if days == 0 else ("कल" if days == 1 else "परसों")
                    reply = f"ठीक है, मैंने {day_word} {spoken_time} के लिए आपकी डॉक्टर अपॉइंटमेंट सहेज ली है।"
                elif lang == "mr-IN":
                    day_word = "आज" if days == 0 else ("उद्या" if days == 1 else "परवा")
                    reply = f"ठीक आहे, मी {day_word} {spoken_time} साठी तुमची डॉक्टरांची भेट जतन केली आहे."
                else:
                    day_word = "today" if days == 0 else "tomorrow"
                    reply = f"Saved your doctor appointment for {day_word} at {spoken_time}."
                return cls._persist_and_return(
                    db, conv, lang, reply,
                    request_id=request_id, intent="appointment_created", knowledge_found=True,
                    source=f"app_db:appointments:{appt.id}",
                    action_executed={"type": "appointment_created", "appointment_id": appt.id},
                )

            if lang == "hi-IN":
                day_word = "आज" if days == 0 else ("कल" if days == 1 else "आने वाली")
                reply = f"ठीक है, {day_word} डॉक्टर के पास जाने का कौन सा समय याद रखना है?"
            elif lang == "mr-IN":
                day_word = "आज" if days == 0 else ("उद्या" if days == 1 else "येणाऱ्या")
                reply = f"ठीक आहे, {day_word} डॉक्टरांच्या भेटीसाठी कोणती वेळ ठेवू?"
            else:
                day_word = "today" if days == 0 else "tomorrow"
                reply = f"Sure, what time is your doctor appointment {day_word}?"
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="appointment_slot", knowledge_found=True,
                source="app_action:appointment_slot",
                pending_action={"type": "appointment_create", "date_offset_days": days, "time_of_day": None},
            )

        # 7. Task creation
        if any(w in normalized for w in TASK_KEYWORDS) and any(
            w in normalized for w in ("add", "create", "set", "remind", "जोड़", "याद", "जोडा", "आठवण")
        ):
            reply = (
                "कौन सा दैनिक काम जोड़ना है? काम का नाम बताएं।" if lang == "hi-IN"
                else ("कोणते दैनंदिन काम जोडायचे आहे? कृपया कामाचे नाव सांगा." if lang == "mr-IN"
                      else "What daily task would you like me to add?")
            )
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="task_slot", knowledge_found=True,
                source="app_action:task_slot", pending_action={"type": "task_create"},
            )

        # 8. Non-diagnostic general health complaint guidance (verified care advice + disclaimer)
        if any(k in normalized for k in HEALTH_COMPLAINT_KEYWORDS) and not _is_informational_question(user_text):
            if lang == "hi-IN":
                reply = (
                    "यह सुनकर चिंता हुई। कृपया थोड़ा आराम करें और साफ पानी पिएँ। "
                    "क्या आपको साथ में चक्कर, बुखार या कमजोरी भी महसूस हो रही है? "
                    "यदि दर्द बढ़े या आराम न मिले तो अपने डॉक्टर से संपर्क करें, और गंभीर स्थिति में 112 पर कॉल करें।"
                )
            elif lang == "mr-IN":
                reply = (
                    "हे ऐकून काळजी वाटली. कृपया थोडा वेळ विश्रांती घ्या आणि स्वच्छ पाणी प्या. "
                    "तुम्हाला सोबत चक्कर, ताप किंवा अशक्तपणाही जाणवत आहे का? "
                    "त्रास वाढल्यास डॉक्टरांशी संपर्क साधा आणि आणीबाणीत ताबडतोब 112 वर कॉल करा."
                )
            else:
                reply = (
                    "I am sorry you are not feeling well. Please rest comfortably and sip water if appropriate. "
                    "Are you also having dizziness, fever, or blurred vision? Please contact your doctor if symptoms continue, "
                    "and call 112 immediately for severe symptoms."
                )
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="health_guidance", knowledge_found=True,
                source="carevaani_knowledge_base:general_health_guidance",
                disclaimer=get_medical_disclaimer(lang),
            )

        # 9. Casual greetings ONLY when short greeting (never mask factual questions)
        if _CASUAL_GREETING_RE.match(user_text.strip()):
            if lang == "hi-IN":
                reply = f"नमस्ते {user.full_name} जी! मैं ठीक हूँ। बताइए, आज मैं आपकी क्या मदद कर सकती हूँ?"
            elif lang == "mr-IN":
                reply = f"नमस्कार {user.full_name}! मी ठीक आहे. सांगा, आज मी तुमची काय मदत करू?"
            else:
                reply = f"Hello {user.full_name}! I am doing well. How can I help you today?"
            return cls._persist_and_return(
                db, conv, lang, reply,
                request_id=request_id, intent="casual_greeting", knowledge_found=True,
                source="demo_assistant_mock",
            )

        # 10. Strict Knowledge Base Validation (runs BEFORE Claude API; blocks unsupported answers)
        kb_result = validate_and_retrieve(user_text, lang, active_topic=active_topic)
        if not kb_result.knowledge_found:
            return cls._persist_and_return(
                db, conv, lang, kb_result.answer,
                request_id=request_id,
                intent="knowledge_unavailable",
                knowledge_found=False,
                source=None,
                fallback_used=True,
                active_topic=kb_result.topic or active_topic,
            )

        # Verified KB evidence exists -> optionally let Claude rephrase strictly from evidence
        history_dicts = [{"sender": m.sender, "content": m.content} for m in prior_db_messages]
        if not history_dicts and payload.history:
            history_dicts = [{"sender": h.sender, "content": h.content} for h in payload.history[-8:]]

        final_answer = kb_result.answer
        final_source = kb_result.source
        if not kb_result.partial:
            claude_phrased = _call_claude_grounded(user, user_text, lang, history_dicts, kb_result.answer)
            if claude_phrased:
                final_answer = claude_phrased
                final_source = f"claude_grounded:{kb_result.topic}"

        return cls._persist_and_return(
            db, conv, lang, final_answer,
            request_id=request_id,
            intent="knowledge_partial" if kb_result.partial else "knowledge_base",
            knowledge_found=True,
            source=final_source,
            fallback_used=False,
            disclaimer=get_medical_disclaimer(lang) if kb_result.requires_disclaimer else None,
            active_topic=kb_result.topic,
        )
