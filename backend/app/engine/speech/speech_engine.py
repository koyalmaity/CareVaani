"""SpeechEngine: the single entry point of the voice pipeline.

audio in -> STT -> (emergency check) -> local quick-intents & knowledge base OR brain -> clean text -> TTS -> audio out
"""
import inspect
import logging
import re
from typing import Any, Awaitable, Callable, Optional

from .config import SpeechSettings
from .elder_content import SUGGESTIONS, TECH_TIPS, SuggestionRotator, lang_pool
from .knowledge_base import KnowledgeBase
from .models import Announcement, AudioClip, Transcript, VoiceTurn
from .proactive_engine import ProactiveEngine
from .speech_to_text import BaseSTT
from .text_cleaner import clean_for_speech
from .text_to_speech import BaseTTS

log = logging.getLogger("carevaani.speech")

# brain(user_id, text, language) -> str | dict | object(.text/.reply, .emergency)
Brain = Callable[[str, str, str], Any]
EmergencyHook = Callable[[str, str], Awaitable[None]]
CallHook = Callable[[str], Awaitable[None]]

_BORED = re.compile(r"(bore|bor ho|akela|akeli|kuch samajh nahi aa raha|time pass|मन नहीं लग|बोर|अकेला|अकेली|lonely|कंटाळा)", re.I)
_TECH = re.compile(r"(phone|mobile|whatsapp|video call|font|volume|otp|internet|app |फोन|मोबाइल|व्हाट्सएप|वीडियो कॉल|आवाज़ कम|मोबाईल)", re.I)
_CALL_FAMILY = re.compile(r"(call|phone|baat|fone|कॉल|फोन|बात|बोलायचे).*(beta|beti|bete|son|daughter|bacche|family|बेटा|बेटी|बच्चे|मुलगा|मुलगी)|"
                          r"(beta|beti|son|daughter|family|बेटा|बेटी|मुलगा|मुलगी).*(call|phone|कॉल|फोन)", re.I)
_PERSONAL_SCHEDULE_QUERY = re.compile(
    r"(show|list|upcoming|my medicine|my task|appointment|yaad dilana|dawa yaad|remind me)", re.I
)
_REPEAT = {
    "hi": "माफ़ कीजिए, मैं ठीक से सुन नहीं पाई। क्या आप एक बार फिर से बोल सकते हैं?",
    "en": "Sorry, I could not hear that clearly. Could you please say it once more?",
    "mr": "माफ करा, मला नीट ऐकू आले नाही. कृपया पुन्हा एकदा सांगाल का?",
}
_CALLING = {
    "hi": "ठीक है, मैं अभी {name} को फोन लगा रही हूं। एक पल रुकिए।",
    "en": "Okay, I am calling {name} for you now. Please wait a moment.",
    "mr": "ठीक आहे, मी आत्ता {name} यांना फोन लावत आहे. थोडा वेळ थांबा.",
}
_EMERGENCY_REPLY = {
    "hi": "घबराइए नहीं, आप बैठ जाइए। मैं अभी आपके घरवालों को बता रही हूं और 112 पर मदद के लिए कह रही हूं।",
    "en": "Please don't worry, sit down. I am informing your family right now. Please call 112 immediately.",
    "mr": "घाबरू नका, शांत बसा. मी ताबडतोब तुमच्या कुटुंबीयांना कळवत आहे. कृपया लगेच 112 वर कॉल करा.",
}


def _norm_lang(lang: Optional[str], default: str = "hi") -> str:
    if not lang:
        return default
    return lang.split("-")[0].lower().strip()


class SpeechEngine:
    def __init__(self, stt: BaseSTT, tts: BaseTTS, brain: Brain, settings: Optional[SpeechSettings] = None,
                 proactive: Optional[ProactiveEngine] = None,
                 emergency_detector: Optional[Callable[[str], bool]] = None,
                 on_emergency: Optional[EmergencyHook] = None,
                 on_call_family: Optional[CallHook] = None):
        self.stt, self.tts, self.brain = stt, tts, brain
        self.s = settings or SpeechSettings()
        self.proactive = proactive
        self.emergency_detector = emergency_detector   # plug your safety/emergency_detector here
        self.on_emergency = on_emergency               # plug emergency_actions (call son/daughter)
        self.on_call_family = on_call_family
        self._rot = SuggestionRotator()
        self._lang: dict[str, str] = {}
        if self.proactive and not self.proactive.on_announce:
            self.proactive.on_announce = None  # announcements are pulled via announcements_for()

    # ------------------------------------------------------------ main flow
    async def handle_audio(self, user_id: str, audio: bytes, mime: str = "audio/wav",
                           language_hint: Optional[str] = None) -> VoiceTurn:
        uid = str(user_id)
        hint = _norm_lang(language_hint, self._lang.get(uid, self.s.default_language))
        t = await self.stt.transcribe(audio, mime, hint)
        lang = _norm_lang(t.language, hint)

        if not t.text or t.confidence < self.s.min_confidence:
            reply = _REPEAT.get(lang, _REPEAT["en"])
            return VoiceTurn(t, reply, await self.speak(reply, lang), lang, needs_repeat=True, source="system")

        return await self.handle_text(uid, t.text, lang, transcript=t)

    async def handle_text(self, user_id: str, text: str, language: Optional[str] = None,
                          transcript: Optional[Transcript] = None) -> VoiceTurn:
        uid = str(user_id)
        lang = _norm_lang(language, self._lang.get(uid, self.s.default_language))
        self._lang[uid] = lang
        if self.proactive:
            self.proactive.note_interaction(uid, lang)

        # 1) Emergency always wins, before anything else.
        if self.emergency_detector and self.emergency_detector(text):
            if self.on_emergency:
                await self.on_emergency(uid, text)
            reply = _EMERGENCY_REPLY.get(lang, _EMERGENCY_REPLY["en"])
            return VoiceTurn(transcript, reply, await self.speak(reply, lang), lang, emergency=True, source="system")

        # 2) Quick local intents & curated elderly-care knowledge base (work offline too).
        local = await self._local_intent(uid, text, lang)
        if local:
            return VoiceTurn(transcript, local, await self.speak(local, lang), lang, source="local")

        # 3) Your orchestrator / brain: intent -> context -> reasoning -> safety -> response
        raw = self.brain(uid, text, lang)
        if inspect.isawaitable(raw):
            raw = await raw
        reply, emergency = self._unpack(raw)

        if emergency and self.on_emergency:
            await self.on_emergency(uid, text)
        audio = await self.speak(reply, lang)
        return VoiceTurn(transcript, reply, audio, lang, emergency=emergency, source="brain")

    # --------------------------------------------------------------- output
    async def speak(self, text: str, language: Optional[str] = None) -> Optional[AudioClip]:
        norm = _norm_lang(language, self.s.default_language)
        lang = norm if norm in self.s.supported_languages else self.s.default_language
        spoken = clean_for_speech(text, lang, self.s.max_spoken_sentences)
        if not spoken:
            return None
        try:
            return await self.tts.synthesize(spoken, lang)
        except Exception as exc:  # noqa: BLE001
            log.warning("TTS synthesis unavailable (%s); returning text-only turn.", exc)
            return None

    async def announcements_for(self, user_id: str) -> list[tuple[Announcement, Optional[AudioClip]]]:
        """Called by the device/app every few seconds. Returns spoken reminders that are due."""
        if not self.proactive:
            return []
        out = []
        for a in self.proactive.pop_pending(str(user_id)):
            out.append((a, await self.speak(a.text, a.language)))
        return out

    async def greet(self, user_id: str, name: str = "", language: Optional[str] = None) -> VoiceTurn:
        from datetime import datetime
        uid = str(user_id)
        lang = _norm_lang(language, self._lang.get(uid, self.s.default_language))
        self._lang[uid] = lang
        if self.proactive:
            self.proactive.note_interaction(uid, lang)
        clean_name = name.strip()
        h = datetime.now().hour
        if lang == "hi":
            part = "सुप्रभात" if h < 12 else "नमस्कार" if h < 17 else "शुभ संध्या"
            who = f" {clean_name} जी," if clean_name else ","
            text = f"{part}{who} मैं आपकी साथी केयरवाणी बोल रही हूँ। आज आप कैसा महसूस कर रहे हैं?"
        elif lang == "mr":
            part = "सुप्रभात" if h < 12 else "नमस्कार" if h < 17 else "शुभ संध्याकाळ"
            who = f" {clean_name}," if clean_name else ","
            text = f"{part}{who} मी तुमची सोबती केअरवाणी बोलत आहे. आज तुम्हाला कसे वाटत आहे?"
        else:
            part = "Good morning" if h < 12 else "Good afternoon" if h < 17 else "Good evening"
            who = f" {clean_name}," if clean_name else ","
            text = f"{part}{who} this is CareVaani, your daily companion. How are you feeling today?"
        return VoiceTurn(None, text, await self.speak(text, lang), lang, source="system")

    # -------------------------------------------------------------- helpers
    async def _local_intent(self, user_id: str, text: str, lang: str) -> Optional[str]:
        l = lang if lang in ("hi", "mr", "en") else "en"
        default_rel = {"hi": "बेटा", "mr": "मुलगा", "en": "your son"}[l]
        name = self.proactive.state[user_id].family_name if self.proactive else default_rel

        if _CALL_FAMILY.search(text):
            if self.on_call_family:
                await self.on_call_family(user_id)
            if self.proactive:
                self.proactive.note_family_call(user_id)
            return _CALLING[l].format(name=name)

        if _BORED.search(text):
            return self._rot.next(user_id, lang_pool(SUGGESTIONS, l), "sugg")

        if _TECH.search(text) and re.search(
            r"(kaise|how|help|madad|सिख|बताओ|बताइए|समझ|problem|dikkat|दिक्कत|कसे)", text, re.I
        ):
            return self._rot.next(user_id, lang_pool(TECH_TIPS, l), "tech")

        # Curated Knowledge Base lookup (skip if asking about personal DB medicine/task schedules)
        if not _PERSONAL_SCHEDULE_QUERY.search(text):
            kb_hit = KnowledgeBase.lookup(text, l)
            if kb_hit:
                return kb_hit["text"]

        return None

    @staticmethod
    def _unpack(raw: Any) -> tuple[str, bool]:
        if isinstance(raw, str):
            return raw, False
        if isinstance(raw, dict):
            return (raw.get("text") or raw.get("reply") or raw.get("response") or "",
                    bool(raw.get("emergency") or raw.get("is_emergency")))
        text = getattr(raw, "text", None) or getattr(raw, "reply", None) or getattr(raw, "response", "") or ""
        return text, bool(getattr(raw, "emergency", False) or getattr(raw, "is_emergency", False))
