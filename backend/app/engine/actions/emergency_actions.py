"""Emergency action handlers connecting the Intelligence Engine to CareVaani SOS services."""

from __future__ import annotations

from typing import Optional, Union

import app.database as database
from app.models.emergency_contact import EmergencyContact
from app.models.user import User
from app.schemas.emergency import EmergencyTriggerRequest
from app.services import emergency_service
from app.services.audit_service import record_audit


async def call_emergency_contact(
    user_id: Union[str, int],
    reason: str = "Emergency assistance requested",
    trigger_phrase: Optional[str] = None,
) -> dict:
    """Trigger SOS alert recording and contact notification for the user."""
    if not str(user_id).isdigit():
        return {
            "ok": False,
            "emergency_number": "112",
            "is_simulated": True,
            "notification_label": "SIMULATED ALERT — No real message was sent.",
            "detail": "Non-numeric user_id; please call 112 directly.",
        }

    db = database.SessionLocal()
    try:
        user = db.query(User).filter(User.id == int(user_id)).first()
        if not user:
            return {
                "ok": False,
                "emergency_number": "112",
                "is_simulated": True,
                "notification_label": "SIMULATED ALERT — No real message was sent.",
                "detail": "User account not found.",
            }

        alert, contacts, is_simulated, label = emergency_service.trigger_emergency_sos(
            db,
            user,
            EmergencyTriggerRequest(reason=reason, trigger_phrase=trigger_phrase),
        )
        return {
            "ok": True,
            "alert_id": alert.id,
            "emergency_number": "112",
            "is_simulated": is_simulated,
            "notification_label": label,
            "contacts_notified": contacts,
            "instructions": emergency_service.EMERGENCY_INSTRUCTIONS,
        }
    finally:
        db.close()


async def notify_family_call_request(user_id: Union[str, int]) -> dict:
    """Look up primary family contact and log a voice call request honestly."""
    if not str(user_id).isdigit():
        return {"ok": False, "contact": None, "is_simulated": True}

    db = database.SessionLocal()
    try:
        uid = int(user_id)
        contact = (
            db.query(EmergencyContact)
            .filter(EmergencyContact.user_id == uid)
            .order_by(EmergencyContact.is_primary.desc(), EmergencyContact.priority_order.asc())
            .first()
        )
        record_audit(
            db,
            action="voice.call_family_requested",
            resource_type="user",
            user_id=uid,
            actor_user_id=uid,
            details=(
                f"Call requested for {contact.name} ({contact.phone})"
                if contact
                else "Call family requested (no emergency contact registered)"
            ),
        )
        return {
            "ok": True,
            "is_simulated": True,
            "contact": (
                {
                    "name": contact.name,
                    "relationship": contact.relationship_label,
                    "phone": contact.phone,
                }
                if contact
                else None
            ),
        }
    finally:
        db.close()

