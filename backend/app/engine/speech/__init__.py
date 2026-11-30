"""CareVaani voice engine: speech in -> brain -> speech out, plus proactive companion and knowledge base."""
from .config import SpeechSettings
from .knowledge_base import KnowledgeBase
from .models import Transcript, AudioClip, VoiceTurn, Announcement
from .speech_to_text import build_stt
from .text_to_speech import build_tts
from .proactive_engine import ProactiveEngine
from .speech_engine import SpeechEngine

__all__ = [
    "SpeechSettings", "KnowledgeBase", "Transcript", "AudioClip", "VoiceTurn", "Announcement",
    "build_stt", "build_tts", "ProactiveEngine", "SpeechEngine",
]
