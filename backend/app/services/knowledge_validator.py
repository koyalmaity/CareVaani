"""Strict Knowledge Base Validator for CareVaani (outside backend/app/engine/).

Validates factual queries strictly against CareVaani's approved Knowledge Base,
detects missing sub-attributes (e.g., undocumented side effects) and partially
supported compound questions, resolves active topic references from conversation
context without ever using history as factual evidence, and returns localized
standard unavailable fallbacks when sufficient evidence does not exist.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from app.engine.speech.knowledge_base import CAREVAANI_KNOWLEDGE_BASE

KB_UNAVAILABLE_MESSAGES: Dict[str, str] = {
    "en-IN": "Sorry, this particular information is not available in my knowledge base.",
    "hi-IN": "क्षमा कीजिए, यह जानकारी मेरे नॉलेज बेस में उपलब्ध नहीं है।",
    "mr-IN": "माफ करा, ही विशिष्ट माहिती माझ्या नॉलेज बेसमध्ये उपलब्ध नाही.",
}

_FOLLOWUP_PRONOUNS = re.compile(
    r"\b(it|its|this|that|same)\b|(?:इसकी|इसके|उसकी|उसके|त्याचे|त्याची|याचे|याची)",
    re.I,
)

_UNSUPPORTED_SUBATTRIBUTES: Tuple[Tuple[str, re.Pattern], ...] = (
    ("side_effects", re.compile(r"(side\s*effect|adverse\s*effect|दुष्प्रभाव|साइड\s*इफेक्ट|दुष्परिणाम|त्रास\s*होतो\s*का)", re.I)),
    ("price_or_brand", re.compile(r"(price|cost|mrp|brand|किंमत|कीमत|दाम|ब्रँड|ब्रांड)", re.I)),
    ("exact_dosage", re.compile(r"(how\s*much\s*dose|exact\s*dosage|कितनी\s*मात्रा|किती\s*डोस)", re.I)),
    ("history_or_news", re.compile(r"(history\s*of|who\s*won|yesterday|capital\s*of|weather|forecast|इतिहास|राजधानी|मौसम|हवामान|काल\s*कोण\s*जिंकले|कल\s*किसने\s*जीता)", re.I)),
)

# Structured medicine facts explicitly approved in CareVaani's KB.
# Missing fields (e.g. side_effects=None) intentionally trigger KB-unavailable responses.
APPROVED_QA_ENTRIES: Tuple[Dict[str, object], ...] = (
    {
        "topic": "medicine_schedule_today_check",
        "patterns": (
            r"(which\s+medicines?\s+should\s+i\s+take\s+today)",
            r"(आज\s*(मुझे\s*)?कौन[-\s]*सी\s*दवाइयाँ\s*(लेनी|खानी)\s*हैं)",
            r"(आज\s*(मी\s*)?कोणती\s*औषधे\s*घ्यायची\s*आहेत)",
        ),
        "responses": {
            "en": "I can check your saved medicine schedule and tell you which medicines are scheduled for today.",
            "hi": "मैं आपकी सेव की गई दवाइयों की समय-सारणी देखकर बता सकती हूँ कि आज कौन-सी दवाइयाँ निर्धारित हैं।",
            "mr": "मी तुमच्या सेव केलेल्या औषधांच्या वेळापत्रकानुसार आज कोणती औषधे ठरलेली आहेत ते सांगू शकते।",
        },
        "requires_disclaimer": False,
    },
    {
        "topic": "medicine_saved_reminder_offer",
        "patterns": (
            r"^\s*remind\s+me\s+to\s+take\s+my\s+medicine[.!?\s]*$",
            r"^\s*मुझे\s*(मेरी\s*)?दवाई\s*(की\s*)?याद\s*दिलाना[.!?।\s]*$",
            r"^\s*मला\s*(माझ्या\s*)?औषधाची\s*आठवण\s*करून\s*द्या[.!?।\s]*$",
        ),
        "responses": {
            "en": "Certainly. I found your saved medicine schedule. Would you like me to set a reminder for the scheduled time?",
            "hi": "ज़रूर। मुझे आपकी सेव की गई दवा की समय-सारणी मिल गई है। क्या आप निर्धारित समय पर रिमाइंडर सेट करना चाहते हैं?",
            "mr": "नक्कीच. मला तुमचे सेव केलेले औषधांचे वेळापत्रक मिळाले आहे. तुम्हाला ठरलेल्या वेळी रिमाइंडर सेट करायचा आहे का?",
        },
        "requires_disclaimer": False,
    },
    {
        "topic": "medicine_dose_taken_confirm_prompt",
        "patterns": (
            r"(i\s+have\s+taken\s+my\s+medicine|i\s+took\s+my\s+medicine)",
            r"(मैंने\s*(अपनी\s*)?(दवा|दवाई)\s*(ले\s*ली|खा\s*ली)\s*(है)?)",
            r"(मी\s*(माझे\s*)?औषध\s*घेतले\s*(आहे)?)",
        ),
        "responses": {
            "en": "Thank you for confirming. Would you like me to mark this scheduled dose as taken?",
            "hi": "पुष्टि करने के लिए धन्यवाद। क्या आप चाहेंगे कि मैं इस निर्धारित खुराक को ली गई दवा के रूप में दर्ज करूँ?",
            "mr": "पुष्टी केल्याबद्दल धन्यवाद. ही औषधाची निर्धारित मात्रा घेतल्याची नोंद करू का?",
        },
        "requires_disclaimer": False,
    },
)

APPROVED_MEDICINE_KB: Dict[str, Dict[str, object]] = {
    "medicine_amlodipine": {
        "patterns": (r"\bamlodipine\b", r"अम्लोडिपाइन", r"अॅम्लोडिपाइन"),
        "facts": {
            "purpose": {
                "en": "Amlodipine is commonly prescribed by doctors for managing high blood pressure and chest-related heart load. Always take only the exact dose your doctor wrote and never change it yourself.",
                "hi": "अम्लोडिपाइन आमतौर पर डॉक्टर द्वारा उच्च रक्तचाप (ब्लड प्रेशर) को नियंत्रित रखने के लिए दी जाती है। हमेशा केवल डॉक्टर द्वारा लिखी गई खुराक ही लें और खुद से बदलाव न करें।",
                "mr": "अॅम्लोडिपाइन हे औषध डॉक्टर सामान्यतः उच्च रक्तदाब नियंत्रित ठेवण्यासाठी देतात. नेहमी डॉक्टरांनी लिहिलेला अचूक डोसच घ्या आणि स्वतःहून बदल करू नका.",
            },
            "side_effects": None,
            "price_or_brand": None,
            "exact_dosage": None,
        },
    },
    "medicine_paracetamol": {
        "patterns": (r"\b(paracetamol|crocin|dolo)\b", r"पैरासिटामोल", r"पॅरासिटामॉल"),
        "facts": {
            "purpose": {
                "en": "Paracetamol is generally used to ease mild fever or everyday body ache. Follow your doctor's instructions and never exceed the advised schedule.",
                "hi": "पैरासिटामोल का उपयोग सामान्यतः हल्के बुखार या शरीर के दर्द में राहत के लिए किया जाता है। कृपया अपने डॉक्टर की सलाह के अनुसार ही इसका सेवन करें।",
                "mr": "पॅरासिटामॉल सामान्यतः सौम्य ताप किंवा अंगदुखी कमी करण्यासाठी वापरले जाते. कृपया डॉक्टरांच्या सल्ल्यानुसारच ते घ्या.",
            },
            "side_effects": None,
            "price_or_brand": None,
            "exact_dosage": None,
        },
    },
    "medicine_metformin": {
        "patterns": (r"\bmetformin\b", r"मेटफॉर्मिन"),
        "facts": {
            "purpose": {
                "en": "Metformin is commonly used under a doctor's guidance to help manage blood sugar levels in diabetes. Always confirm timing with food and exact dosage with your doctor.",
                "hi": "मेटफॉर्मिन का उपयोग डॉक्टर की देखरेख में शुगर (मधुमेह) को नियंत्रित रखने के लिए किया जाता है। भोजन के साथ लेने का समय और सही खुराक हमेशा अपने डॉक्टर से पूछें।",
                "mr": "मेटफॉर्मिन हे औषध डॉक्टरांच्या मार्गदर्शनाखाली मधुमेह (साखर) नियंत्रित ठेवण्यासाठी वापरले जाते. जेवणासोबत घेण्याची वेळ आणि अचूक डोस नेहमी डॉक्टरांकडून तपासून घ्या.",
            },
            "side_effects": None,
            "price_or_brand": None,
            "exact_dosage": None,
        },
    },
}

_PARTIAL_SPLIT_RE = re.compile(r"\s+(?:and\s+also|and|also|और|आणि)\s+", re.I)


@dataclass
class KnowledgeValidationResult:
    knowledge_found: bool
    answer: str
    language: str
    source: Optional[str] = None
    topic: Optional[str] = None
    partial: bool = False
    fallback_used: bool = False
    requires_disclaimer: bool = False


def get_kb_unavailable_message(language: str) -> str:
    """Return the standardized KB unavailable fallback in the requested language."""
    return KB_UNAVAILABLE_MESSAGES.get(language, KB_UNAVAILABLE_MESSAGES["en-IN"])


def _short_lang(language: str) -> str:
    short = (language or "en-IN").split("-")[0].lower().strip()
    return short if short in ("en", "hi", "mr") else "en"


def _requested_subattribute(text: str) -> Optional[str]:
    for attr_name, pattern in _UNSUPPORTED_SUBATTRIBUTES:
        if pattern.search(text):
            return attr_name
    return None


def _lookup_medicine_entry(text: str, active_topic: Optional[str]) -> Optional[Tuple[str, Dict[str, object]]]:
    for topic, entry in APPROVED_MEDICINE_KB.items():
        if any(re.search(pat, text, re.I) for pat in entry["patterns"]):
            return topic, entry
    if active_topic and active_topic in APPROVED_MEDICINE_KB and _FOLLOWUP_PRONOUNS.search(text):
        return active_topic, APPROVED_MEDICINE_KB[active_topic]
    return None


def _lookup_single_clause(
    text: str,
    language: str,
    active_topic: Optional[str] = None,
) -> Optional[KnowledgeValidationResult]:
    cleaned = (text or "").strip()
    if not cleaned:
        return None
    short = _short_lang(language)
    subattr = _requested_subattribute(cleaned)

    # 1. Check structured medicine KB first (handles follow-ups like "What are its side effects?")
    med_hit = _lookup_medicine_entry(cleaned, active_topic)
    if med_hit:
        topic, entry = med_hit
        facts = entry["facts"]
        if subattr:
            attr_val = facts.get(subattr)
            if not attr_val:
                return KnowledgeValidationResult(
                    knowledge_found=False,
                    answer=get_kb_unavailable_message(language),
                    language=language,
                    source=None,
                    topic=topic,
                    fallback_used=True,
                )
        purpose = facts.get("purpose") or {}
        text_out = purpose.get(short) or purpose.get("en")
        return KnowledgeValidationResult(
            knowledge_found=True,
            answer=text_out,
            language=language,
            source=f"carevaani_knowledge_base:{topic}",
            topic=topic,
            requires_disclaimer=True,
            fallback_used=False,
        )

    # 2. If user is asking about an undocumented subattribute on an active general topic or unknown entity
    if subattr:
        return KnowledgeValidationResult(
            knowledge_found=False,
            answer=get_kb_unavailable_message(language),
            language=language,
            source=None,
            topic=active_topic,
            fallback_used=True,
        )

    # 3. Check CareVaani's approved multilingual Q&A entries
    for qa in APPROVED_QA_ENTRIES:
        if any(re.search(pat, cleaned, flags=re.IGNORECASE) for pat in qa["patterns"]):
            ans = qa["responses"].get(short) or qa["responses"]["en"]
            return KnowledgeValidationResult(
                knowledge_found=True,
                answer=ans,
                language=language,
                source=f"carevaani_knowledge_base:{qa['topic']}",
                topic=str(qa["topic"]),
                requires_disclaimer=bool(qa.get("requires_disclaimer", False)),
                fallback_used=False,
            )

    # 4. Check CareVaani's configured Knowledge Base documents
    for entry in CAREVAANI_KNOWLEDGE_BASE:
        for pat in entry.patterns:
            if re.search(pat, cleaned, flags=re.IGNORECASE):
                ans = entry.responses.get(short) or entry.responses["en"]
                return KnowledgeValidationResult(
                    knowledge_found=True,
                    answer=ans,
                    language=language,
                    source=f"carevaani_knowledge_base:{entry.topic}",
                    topic=entry.topic,
                    requires_disclaimer=entry.requires_disclaimer,
                    fallback_used=False,
                )

    return None


def validate_and_retrieve(
    text: str,
    language: str,
    active_topic: Optional[str] = None,
) -> KnowledgeValidationResult:
    """Validate whether sufficient KB evidence exists; handle partial compound queries cleanly."""
    cleaned = (text or "").strip()
    if not cleaned:
        return KnowledgeValidationResult(
            knowledge_found=False,
            answer=get_kb_unavailable_message(language),
            language=language,
            source=None,
            fallback_used=True,
        )

    # First check compound requests like "Tell me about Amlodipine and its side effects"
    parts = [p.strip() for p in _PARTIAL_SPLIT_RE.split(cleaned) if p.strip()]
    if len(parts) >= 2:
        supported_results = []
        unsupported_seen = False
        current_topic = active_topic
        for part in parts:
            res = _lookup_single_clause(part, language, active_topic=current_topic)
            if res and res.knowledge_found:
                supported_results.append(res)
                if res.topic:
                    current_topic = res.topic
            else:
                unsupported_seen = True

        if supported_results and unsupported_seen:
            combined_answer = " ".join(r.answer for r in supported_results)
            unavailable_note = get_kb_unavailable_message(language)
            first = supported_results[0]
            return KnowledgeValidationResult(
                knowledge_found=True,
                answer=f"{combined_answer} {unavailable_note}",
                language=language,
                source=first.source,
                topic=first.topic,
                partial=True,
                requires_disclaimer=any(r.requires_disclaimer for r in supported_results),
                fallback_used=False,
            )

    direct = _lookup_single_clause(cleaned, language, active_topic=active_topic)
    if direct is not None:
        return direct

    return KnowledgeValidationResult(
        knowledge_found=False,
        answer=get_kb_unavailable_message(language),
        language=language,
        source=None,
        topic=active_topic,
        fallback_used=True,
    )

