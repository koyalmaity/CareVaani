"""Voice / Companion text interaction router.

INTEGRATION BOUNDARY NOTE:
This endpoint currently delegates to `DemoAssistantService.process_message(...)`,
which lives outside `backend/app/engine/`. When you implement your CareVaani
Intelligence Engine inside `backend/app/engine/`, replace the call below with
your engine's orchestrator.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.voice import AssistantMessageRequest, AssistantMessageResponse
from app.security.authentication import get_current_user
from app.services.demo_assistant_service import DemoAssistantService

router = APIRouter(prefix="/api/voice", tags=["Voice Companion"])


@router.post("/message", response_model=AssistantMessageResponse)
def send_companion_message(
    payload: AssistantMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # FUTURE ENGINE INTEGRATION POINT:
    # Replace DemoAssistantService.process_message(db, current_user, payload)
    # with your Intelligence Engine orchestrator once implemented.
    return DemoAssistantService.process_message(db, current_user, payload)

