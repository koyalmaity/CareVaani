from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Transcript:
    text: str
    language: str
    confidence: float
    duration_s: float = 0.0


@dataclass
class AudioClip:
    data: bytes
    mime: str          # audio/mpeg or audio/wav
    language: str


@dataclass
class VoiceTurn:
    transcript: Optional[Transcript]
    reply_text: str
    audio: Optional[AudioClip]
    language: str
    needs_repeat: bool = False
    emergency: bool = False
    source: str = "brain"   # brain | local | system


@dataclass
class Announcement:
    user_id: str
    kind: str              # medicine | appointment | task | call_family | routine | suggestion | tech_tip
    text: str
    language: str
    priority: int = 1      # 1 normal, 2 important, 3 urgent
    created_at: datetime = field(default_factory=datetime.now)

