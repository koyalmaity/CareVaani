"""Emergency SOS, contacts, alerts, and basic phrase check router."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.emergency import (
    AlertOut,
    EmergencyContactCreate,
    EmergencyContactOut,
    EmergencyTriggerRequest,
    EmergencyTriggerResponse,
)
from app.security.authentication import get_current_user
from app.services import emergency_service

router = APIRouter(prefix="/api/emergency", tags=["Emergency SOS"])


class PhraseCheckRequest(BaseModel):
    text: str


@router.get("/contacts", response_model=List[EmergencyContactOut])
def list_contacts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return emergency_service.list_emergency_contacts(db, current_user.id)


@router.post("/contacts", response_model=EmergencyContactOut, status_code=status.HTTP_201_CREATED)
def add_contact(
    payload: EmergencyContactCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return emergency_service.add_emergency_contact(db, current_user.id, payload)


@router.delete("/contacts/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(
    contact_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    emergency_service.delete_emergency_contact(db, current_user.id, contact_id)
    return None


@router.post("/sos", response_model=EmergencyTriggerResponse)
def trigger_sos(
    payload: EmergencyTriggerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alert, summaries, is_simulated, label = emergency_service.trigger_emergency_sos(
        db, current_user, payload
    )
    return EmergencyTriggerResponse(
        alert=AlertOut.model_validate(alert),
        emergency_number="112",
        instructions=emergency_service.EMERGENCY_INSTRUCTIONS,
        notification_label=label,
        is_simulated=is_simulated,
        contacts_notified=summaries,
    )


@router.post("/check-phrase")
def check_phrase(
    payload: PhraseCheckRequest,
    current_user: User = Depends(get_current_user),
):
    matched = emergency_service.detect_basic_emergency_phrase(payload.text)
    return {
        "is_emergency": matched is not None,
        "matched_phrase": matched,
        "emergency_number": "112",
    }


@router.get("/alerts", response_model=List[AlertOut])
def list_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return emergency_service.list_alerts(db, current_user.id)


@router.post("/alerts/{alert_id}/resolve", response_model=AlertOut)
def resolve_alert(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return emergency_service.resolve_alert(db, current_user.id, alert_id)

