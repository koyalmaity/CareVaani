"""HTTP endpoints for the CareVaani SpeechEngine.

POST /voice/talk            audio file in  -> transcript + reply text + reply audio (base64)
POST /voice/talk/stream     audio file in  -> reply audio bytes directly
GET  /voice/announcements   device polls this; returns due reminders/suggestions with audio
POST /voice/greet           morning / welcome greeting
POST /voice/speak           synthesize short speech audio for any reminder/reply text
"""
from __future__ import annotations

import base64
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from app.engine.speech import SpeechEngine

router = APIRouter(prefix="/voice", tags=["Voice Engine"])

_engine: SpeechEngine | None = None


def set_engine(engine: SpeechEngine) -> None:
    global _engine
    _engine = engine


def get_engine() -> SpeechEngine:
    if _engine is None:
        raise HTTPException(
            status_code=503,
            detail="SpeechEngine not initialised. Call set_engine() on startup.",
        )
    return _engine


def _b64(clip) -> Optional[str]:
    return base64.b64encode(clip.data).decode() if clip else None


@router.post("/talk")
async def talk(
    user_id: str = Form(...),
    audio: UploadFile = File(...),
    language_hint: Optional[str] = Form(default=None),
    engine: SpeechEngine = Depends(get_engine),
):
    turn = await engine.handle_audio(
        user_id,
        await audio.read(),
        audio.content_type or "audio/wav",
        language_hint=language_hint,
    )
    return {
        "heard": turn.transcript.text if turn.transcript else "",
        "language": turn.language,
        "reply_text": turn.reply_text,
        "reply_audio_b64": _b64(turn.audio),
        "audio_mime": turn.audio.mime if turn.audio else None,
        "needs_repeat": turn.needs_repeat,
        "emergency": turn.emergency,
        "source": turn.source,
    }


@router.post("/talk/stream")
async def talk_stream(
    user_id: str = Form(...),
    audio: UploadFile = File(...),
    language_hint: Optional[str] = Form(default=None),
    engine: SpeechEngine = Depends(get_engine),
):
    turn = await engine.handle_audio(
        user_id,
        await audio.read(),
        audio.content_type or "audio/wav",
        language_hint=language_hint,
    )
    if not turn.audio:
        return Response(
            content=b"",
            status_code=204,
            headers={
                "X-Reply-Text": base64.b64encode(turn.reply_text.encode()).decode(),
                "X-Emergency": str(turn.emergency).lower(),
            },
        )
    return Response(
        content=turn.audio.data,
        media_type=turn.audio.mime,
        headers={
            "X-Reply-Text": base64.b64encode(turn.reply_text.encode()).decode(),
            "X-Emergency": str(turn.emergency).lower(),
        },
    )


@router.get("/announcements")
async def announcements(user_id: str, engine: SpeechEngine = Depends(get_engine)):
    items = await engine.announcements_for(user_id)
    return [
        {
            "kind": a.kind,
            "text": a.text,
            "language": a.language,
            "priority": a.priority,
            "audio_b64": _b64(clip),
            "audio_mime": clip.mime if clip else None,
        }
        for a, clip in items
    ]


@router.post("/greet")
async def greet(
    user_id: str = Form(...),
    name: str = Form(""),
    language: str = Form("hi"),
    engine: SpeechEngine = Depends(get_engine),
):
    t = await engine.greet(user_id, name, language)
    return {
        "reply_text": t.reply_text,
        "language": t.language,
        "reply_audio_b64": _b64(t.audio),
        "audio_mime": t.audio.mime if t.audio else None,
    }


@router.post("/speak")
async def speak_text(
    text: str = Form(...),
    language: str = Form("en"),
    engine: SpeechEngine = Depends(get_engine),
):
    clip = await engine.speak(text, language)
    return {
        "reply_text": text,
        "language": language,
        "reply_audio_b64": _b64(clip),
        "audio_mime": clip.mime if clip else None,
    }

