import os
from dataclasses import dataclass


@dataclass
class SpeechSettings:
    # ---- Speech to text ----
    stt_provider: str = os.getenv("CV_STT_PROVIDER", "whisper")      # whisper | mock
    whisper_model: str = os.getenv("CV_WHISPER_MODEL", "small")      # small handles Hindi/Hinglish well
    whisper_compute: str = os.getenv("CV_WHISPER_COMPUTE", "int8")   # int8 = runs on CPU
    min_confidence: float = float(os.getenv("CV_MIN_CONFIDENCE", "0.45"))

    # ---- Text to speech ----
    tts_provider: str = os.getenv("CV_TTS_PROVIDER", "gtts")         # gtts | pyttsx3 | mock
    slow_speech: bool = os.getenv("CV_SLOW_SPEECH", "false").lower() == "true"  # playbackRate handles gentle pacing cleanly
    max_spoken_sentences: int = int(os.getenv("CV_MAX_SENTENCES", "4"))        # short answers only

    # ---- Languages ----
    default_language: str = os.getenv("CV_DEFAULT_LANG", "hi")
    supported_languages: tuple = ("hi", "en", "mr", "gu", "bn", "ta", "te", "kn", "ml", "pa")

    # ---- Proactive companion ----
    tick_seconds: int = 20
    idle_minutes_before_suggestion: int = 90     # bored/quiet for this long -> gentle suggestion
    family_call_after_days: int = 2             # nudge to call children if no call for N days
    quiet_hours: tuple = (21, 7)                # no suggestions between 9 pm and 7 am
    tech_tip_time: str = "11:00"                # one small technology tip a day

