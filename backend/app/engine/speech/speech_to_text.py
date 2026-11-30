"""Speech-to-text providers. Default: faster-whisper (offline, Hindi/English/Hinglish)."""
import asyncio
import math
import os
import tempfile
from abc import ABC, abstractmethod
from typing import Optional

from .config import SpeechSettings
from .models import Transcript

_EXT = {"audio/wav": ".wav", "audio/x-wav": ".wav", "audio/mpeg": ".mp3", "audio/mp3": ".mp3",
        "audio/webm": ".webm", "audio/ogg": ".ogg", "audio/mp4": ".m4a", "audio/m4a": ".m4a"}

# Biases Whisper towards words elderly users actually say.
_PROMPT = ("Namaste. Dawai, goli, tablet, BP, sugar, doctor, beta, beti, chakkar, ulti, "
           "sar dard, seene mein dard, saans, mujhe yaad dilana.")


def _normalize_lang(code: Optional[str]) -> Optional[str]:
    if not code:
        return None
    return code.split("-")[0].lower().strip()


class BaseSTT(ABC):
    @abstractmethod
    async def transcribe(self, audio: bytes, mime: str = "audio/wav",
                         language_hint: Optional[str] = None) -> Transcript: ...


class FasterWhisperSTT(BaseSTT):
    def __init__(self, settings: SpeechSettings):
        self.s = settings
        self._model = None

    def _load(self):
        if self._model is None:
            from faster_whisper import WhisperModel
            device = "cpu" if self.s.whisper_compute == "int8" else "auto"
            self._model = WhisperModel(self.s.whisper_model, device=device,
                                       compute_type=self.s.whisper_compute)
        return self._model

    def _run(self, audio: bytes, mime: str, hint: Optional[str]) -> Transcript:
        model = self._load()
        norm_hint = _normalize_lang(hint)
        with tempfile.NamedTemporaryFile(suffix=_EXT.get(mime, ".wav"), delete=False) as f:
            f.write(audio)
            path = f.name
        try:
            segments, info = model.transcribe(
                path,
                language=norm_hint if norm_hint in self.s.supported_languages else None,
                vad_filter=True,                  # ignore TV / silence
                beam_size=5,
                initial_prompt=_PROMPT,
                condition_on_previous_text=False,
            )
            segs = list(segments)
        finally:
            os.unlink(path)

        text = " ".join(s.text.strip() for s in segs).strip()
        if segs:
            avg_lp = sum(s.avg_logprob for s in segs) / len(segs)
            conf = max(0.0, min(1.0, math.exp(avg_lp)))
        else:
            conf = 0.0
        lang = info.language if info.language in self.s.supported_languages else self.s.default_language
        return Transcript(text=text, language=lang, confidence=conf, duration_s=info.duration)

    async def transcribe(self, audio, mime="audio/wav", language_hint=None) -> Transcript:
        return await asyncio.to_thread(self._run, audio, mime, language_hint)


class MockSTT(BaseSTT):
    """For tests / demos without a model. Treats the audio bytes as UTF-8 text."""
    async def transcribe(self, audio, mime="audio/wav", language_hint=None) -> Transcript:
        try:
            text = audio.decode("utf-8")
        except UnicodeDecodeError:
            text = ""
        norm_hint = _normalize_lang(language_hint)
        lang = "hi" if any("\u0900" <= c <= "\u097f" for c in text) else (norm_hint or "en")
        return Transcript(text=text, language=lang, confidence=0.9 if text else 0.0)


def build_stt(settings: SpeechSettings) -> BaseSTT:
    if settings.stt_provider == "mock":
        return MockSTT()
    return FasterWhisperSTT(settings)

