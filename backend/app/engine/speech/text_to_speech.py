"""Text-to-speech providers. gTTS (Indian accent, many Indian languages) with offline fallback."""
import asyncio
import io
import os
import struct
import tempfile
from abc import ABC, abstractmethod

from .config import SpeechSettings
from .models import AudioClip


def _silent_wav_bytes(duration_ms: int = 100, sample_rate: int = 8000) -> bytes:
    """Create a tiny valid PCM WAV header + silence for offline/test mock TTS."""
    num_samples = int(sample_rate * duration_ms / 1000)
    data_size = num_samples * 2
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + data_size,
        b"WAVE",
        b"fmt ",
        16,
        1,
        1,
        sample_rate,
        sample_rate * 2,
        2,
        16,
        b"data",
        data_size,
    )
    return header + (b"\x00\x00" * num_samples)


class BaseTTS(ABC):
    @abstractmethod
    async def synthesize(self, text: str, language: str) -> AudioClip: ...


class GTTSProvider(BaseTTS):
    def __init__(self, settings: SpeechSettings):
        self.s = settings

    def _run(self, text: str, language: str) -> AudioClip:
        from gtts import gTTS
        tts = gTTS(text=text, lang=language, tld="co.in", slow=self.s.slow_speech)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        return AudioClip(data=buf.getvalue(), mime="audio/mpeg", language=language)

    async def synthesize(self, text, language) -> AudioClip:
        return await asyncio.to_thread(self._run, text, language)


class Pyttsx3Provider(BaseTTS):
    """Fully offline. Voice quality is basic, Hindi needs a system voice installed."""
    def __init__(self, settings: SpeechSettings):
        self.s = settings

    def _run(self, text: str, language: str) -> AudioClip:
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty("rate", 120 if self.s.slow_speech else 160)
        for v in engine.getProperty("voices"):
            if language in (v.id or "").lower() or language in str(getattr(v, "languages", "")).lower():
                engine.setProperty("voice", v.id)
                break
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            path = f.name
        try:
            engine.save_to_file(text, path)
            engine.runAndWait()
            with open(path, "rb") as fh:
                data = fh.read()
        finally:
            os.unlink(path)
        return AudioClip(data=data, mime="audio/wav", language=language)

    async def synthesize(self, text, language) -> AudioClip:
        return await asyncio.to_thread(self._run, text, language)


class MockTTS(BaseTTS):
    """Lightweight deterministic TTS for tests and headless environments."""
    async def synthesize(self, text: str, language: str) -> AudioClip:
        return AudioClip(data=_silent_wav_bytes(), mime="audio/wav", language=language)


class FallbackTTS(BaseTTS):
    """Tries providers in order. If internet is down, falls back to offline voice."""
    def __init__(self, providers: list[BaseTTS]):
        self.providers = providers

    async def synthesize(self, text, language) -> AudioClip:
        last_err = None
        for p in self.providers:
            try:
                return await p.synthesize(text, language)
            except Exception as e:  # noqa: BLE001
                last_err = e
        raise RuntimeError(f"All TTS providers failed: {last_err}")


def build_tts(settings: SpeechSettings) -> BaseTTS:
    if settings.tts_provider == "mock":
        return MockTTS()
    if settings.tts_provider == "pyttsx3":
        return Pyttsx3Provider(settings)
    return FallbackTTS([GTTSProvider(settings), Pyttsx3Provider(settings)])

