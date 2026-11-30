"""Voice / Companion interaction router.

Integrates request-level idempotency, independent emergency safety checks,
SpeechEngine local quick-intents, DB-backed multi-turn DemoAssistantService,
and KnowledgeBase validation cleanly outside backend/app/engine/.
"""

from __future__ import annotations

import asyncio
import base64
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.engine.speech.knowledge_base import KnowledgeBase
from app.engine.speech.text_to_speech import MockTTS
from app.models.user import User
from app.routers import voice_routes
from app.schemas.voice import AssistantMessageRequest, AssistantMessageResponse
from app.security.authentication import get_current_user
from app.services.demo_assistant_service import (
    DemoAssistantService,
    _is_informational_question,
    _is_personal_db_query,
    get_medical_disclaimer,
)
from app.services.knowledge_validator import _FOLLOWUP_PRONOUNS, _requested_subattribute

router = APIRouter(prefix="/api/voice", tags=["Voice Companion"])

_PERSONAL_REMINDER_TRIGGERS = (
    "remind",
    "reminder",
    "add medicine",
    "show medicine",
    "my medicine",
    "taken my medicine",
    "took my medicine",
    "medicines should i take",
    "my task",
    "upcoming",
    "schedule",
    "याद",
    "रिमाइंड",
    "दवाई ले ली",
    "आठवण",
    "औषध घेतले",
    "वेळापत्रक",
)


async def _maybe_speak(engine, text: str, short_lang: str, include_audio: bool):
    """Synthesize server audio when using MockTTS or explicitly requested."""
    if engine is None or (not include_audio and not isinstance(engine.tts, MockTTS)):
        return None
    try:
        return await asyncio.wait_for(engine.speak(text, short_lang), timeout=3.0)
    except Exception:  # noqa: BLE001
        return None


@router.post("/message", response_model=AssistantMessageResponse)
async def send_companion_message(
    payload: AssistantMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.user_id is not None and payload.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access another user's assistant session",
        )

    request_id = (payload.request_id or "").strip() or str(uuid.uuid4())
    payload.request_id = request_id

    existing = DemoAssistantService.find_existing_by_request_id(db, current_user.id, request_id)
    if existing is not None:
        return existing

    engine = voice_routes._engine
    short_lang = payload.language.split("-")[0].lower().strip()

    if engine is not None:
        uid = str(current_user.id)
        if engine.proactive:
            engine.proactive.note_interaction(uid, short_lang)

        # 1. Check SpeechEngine emergency detector first (independent of KB & AI)
        if engine.emergency_detector and engine.emergency_detector(payload.text):
            res = DemoAssistantService.process_message(db, current_user, payload)
            clip = await _maybe_speak(engine, res.reply_text, short_lang, payload.include_audio)
            res.source = "speech_engine_emergency"
            if clip:
                res.reply_audio_b64 = base64.b64encode(clip.data).decode()
                res.audio_mime = clip.mime
            return res

        # 2. Check SpeechEngine local quick-intents ONLY when not inside a multi-turn flow,
        # DB query, reminder action, or sub-attribute / pronoun follow-up query
        normalized_text = payload.text.lower()
        has_pending = DemoAssistantService.has_pending_action(db, current_user.id, payload.conversation_id)
        active_topic = DemoAssistantService.get_active_topic(db, current_user.id, payload.conversation_id)
        bypass_local = (
            has_pending
            or _is_personal_db_query(payload.text) is not None
            or _is_informational_question(payload.text)
            or _requested_subattribute(payload.text) is not None
            or (active_topic is not None and _FOLLOWUP_PRONOUNS.search(payload.text) is not None)
            or any(k in normalized_text for k in _PERSONAL_REMINDER_TRIGGERS)
        )
        local_reply = None if bypass_local else await engine._local_intent(uid, payload.text, short_lang)
        if local_reply:
            kb_hit = KnowledgeBase.lookup(payload.text, short_lang)
            topic = kb_hit["topic"] if kb_hit else None
            disc = get_medical_disclaimer(payload.language) if (kb_hit and kb_hit["requires_disclaimer"]) else None
            conv, saved_req_id, saved_resp_id = DemoAssistantService.save_turn(
                db,
                current_user,
                payload.conversation_id,
                payload.language,
                payload.text,
                local_reply,
                is_emergency=False,
                request_id=request_id,
                source="speech_engine_local",
                intent="knowledge_base" if kb_hit else "companion_quick_intent",
                knowledge_found=True,
                fallback_used=False,
                active_topic=topic,
                disclaimer=disc,
            )
            clip = await _maybe_speak(engine, local_reply, short_lang, payload.include_audio)
            return AssistantMessageResponse(
                request_id=saved_req_id,
                response_id=saved_resp_id,
                conversation_id=conv.id,
                answer=local_reply,
                reply_text=local_reply,
                language=payload.language,
                knowledge_found=True,
                source="speech_engine_local",
                fallback_used=False,
                intent="knowledge_base" if kb_hit else "companion_quick_intent",
                mode="demo_assistant",
                disclaimer=disc,
                reply_audio_b64=base64.b64encode(clip.data).decode() if clip else None,
                audio_mime=clip.mime if clip else None,
            )

    # 3. DB-aware DemoAssistantService + strict KB validation + optional grounded Claude API
    res = DemoAssistantService.process_message(db, current_user, payload)
    clip = await _maybe_speak(engine, res.reply_text, short_lang, payload.include_audio)
    if clip:
        res.reply_audio_b64 = base64.b64encode(clip.data).decode()
        res.audio_mime = clip.mime
    return res
