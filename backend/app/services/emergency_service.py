"""Emergency SOS trigger, contact management, and simple demo-level phrase detection."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.emergency_contact import EmergencyContact
from app.models.user import User
from app.schemas.emergency import EmergencyContactCreate, EmergencyTriggerRequest
from app.services.audit_service import record_audit
from app.services.notification_service import notify_emergency_contacts

# Basic demo-level phrase list outside the Intelligence Engine (Section 9).
# Replace or augment inside backend/app/engine/safety/emergency_detector.py later.
BASIC_EMERGENCY_PHRASES = (
    "chest pain",
    "pain in chest",
    "heart attack",
    "difficulty breathing",
    "can't breathe",
    "cannot breathe",
    "shortness of breath",
    "trouble breathing",
    "stroke",
    "face drooping",
    "slurred speech",
    "fainting",
    "fainted",
    "unconscious",
    "severe bleeding",
    "heavy bleeding",
    "help me",
    "emergency",
    "sos",
    "call ambulance",
    "seene mein dard",
    "chhati mein dard",
    "saans nahi",
    "saans lene mein",
    "behosh",
    "chakkar",
    "khoon beh raha",
    "bachao",
    "madad",
    "chhatit dukhtay",
    "छातीत दुखत",
    "श्वास घ्यायला",
    "श्वास घेता येत नाही",
    "मदत करा",
    "बेशुद्ध",
    "सीने में दर्द",
    "सांस लेने में",
    "सांस नहीं",
    "बेहोश",
    "बेहोशी",
    "बचाओ",
    "चक्कर",
    "रक्तस्राव",
    "खून बह",
    "पक्षाघात",
    "लकवा",
)

EMERGENCY_INSTRUCTIONS = [
    "Stay calm and sit or lie down in a safe position.",
    "Call India's national emergency helpline 112 immediately.",
    "Unlock your front door if you can safely reach it so help can enter.",
    "Keep your phone nearby and speak clearly with emergency responders.",
]


def detect_basic_emergency_phrase(text: str) -> Optional[str]:
    """Simple demo-level keyword match for immediate emergency safety."""
    normalized = (text or "").lower().strip()
    for phrase in BASIC_EMERGENCY_PHRASES:
        if phrase in normalized:
            return phrase
    return None


def list_emergency_contacts(db: Session, user_id: int) -> List[EmergencyContact]:
    return (
        db.query(EmergencyContact)
        .filter(EmergencyContact.user_id == user_id)
        .order_by(EmergencyContact.is_primary.desc(), EmergencyContact.priority_order.asc())
        .all()
    )


def add_emergency_contact(
    db: Session, user_id: int, payload: EmergencyContactCreate
) -> EmergencyContact:
    if payload.is_primary:
        db.query(EmergencyContact).filter(EmergencyContact.user_id == user_id).update(
            {"is_primary": False}
        )
    contact = EmergencyContact(
        user_id=user_id,
        name=payload.name.strip(),
        relationship_label=payload.relationship_label.strip(),
        phone=payload.phone.strip(),
        email=payload.email,
        priority_order=payload.priority_order,
        is_primary=payload.is_primary,
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


def delete_emergency_contact(db: Session, user_id: int, contact_id: int) -> None:
    contact = (
        db.query(EmergencyContact)
        .filter(EmergencyContact.id == contact_id, EmergencyContact.user_id == user_id)
        .first()
    )
    if not contact:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emergency contact not found")
    db.delete(contact)
    db.commit()


def trigger_emergency_sos(
    db: Session, user: User, payload: EmergencyTriggerRequest
) -> Tuple[Alert, List[str], bool, str]:
    """Record an emergency SOS alert and notify registered contacts honestly."""
    contacts = list_emergency_contacts(db, user.id)
    summary_text = payload.reason
    if payload.location_hint:
        summary_text = f"{summary_text} (Location note: {payload.location_hint})"

    summaries, is_simulated, label = notify_emergency_contacts(
        contacts=contacts,
        elder_name=user.full_name,
        message=summary_text,
    )

    alert = Alert(
        user_id=user.id,
        alert_type="emergency_sos",
        severity="critical",
        title="Emergency SOS Activated",
        message=summary_text,
        trigger_phrase=payload.trigger_phrase,
        status="active",
        notification_status=label,
        is_simulated=is_simulated,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)

    record_audit(
        db,
        action="emergency.sos_triggered",
        resource_type="alert",
        user_id=user.id,
        actor_user_id=user.id,
        resource_id=str(alert.id),
        details=f"{label} | {summary_text}",
    )
    return alert, summaries, is_simulated, label


def list_alerts(db: Session, user_id: int, limit: int = 30) -> List[Alert]:
    return (
        db.query(Alert)
        .filter(Alert.user_id == user_id)
        .order_by(Alert.created_at.desc())
        .limit(limit)
        .all()
    )


def resolve_alert(db: Session, user_id: int, alert_id: int) -> Alert:
    alert = db.query(Alert).filter(Alert.id == alert_id, Alert.user_id == user_id).first()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")
    alert.status = "resolved"
    alert.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)
    return alert

