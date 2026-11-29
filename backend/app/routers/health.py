"""Non-diagnostic basic health complaint guidance router."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.emergency import EmergencyTriggerRequest
from app.schemas.health import HealthComplaintRequest, HealthGuidanceResponse
from app.security.authentication import get_current_user
from app.services import emergency_service
from app.services.demo_assistant_service import MEDICAL_DISCLAIMER

router = APIRouter(prefix="/api/health", tags=["Health Assistance"])


@router.post("/guidance", response_model=HealthGuidanceResponse)
def report_health_symptoms(
    payload: HealthComplaintRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Provide non-diagnostic safety guidance and escalate serious symptoms to 112."""
    matched_emergency = emergency_service.detect_basic_emergency_phrase(payload.symptoms)
    if matched_emergency or payload.severity == "severe":
        alert, _, _, label = emergency_service.trigger_emergency_sos(
            db,
            current_user,
            EmergencyTriggerRequest(
                reason=f"Severe health complaint reported: {payload.symptoms}",
                trigger_phrase=matched_emergency or "severe_severity",
            ),
        )
        return HealthGuidanceResponse(
            is_emergency=True,
            guidance=(
                "Your symptoms may require urgent medical attention. Please stop physical activity, "
                f"sit or lie safely, and call 112 right away. ({label} | Alert #{alert.id})"
            ),
            recommended_steps=emergency_service.EMERGENCY_INSTRUCTIONS,
            disclaimer=MEDICAL_DISCLAIMER,
            emergency_number="112",
            alert_recorded=True,
        )

    steps = [
        "Rest comfortably in a calm, ventilated space.",
        "Keep clean water nearby and stay hydrated if appropriate for you.",
        "Contact your primary doctor or a trusted family member if discomfort persists.",
        "Seek urgent help (call 112) immediately if you develop chest pain, breathing trouble, or dizziness.",
    ]
    return HealthGuidanceResponse(
        is_emergency=False,
        guidance=(
            "Thank you for sharing how you feel. CareVaani does not diagnose conditions or "
            "prescribe medicines. Please monitor your symptoms gently and reach out to your "
            "doctor or family caregiver for medical advice."
        ),
        recommended_steps=steps,
        disclaimer=MEDICAL_DISCLAIMER,
        emergency_number="112",
        alert_recorded=False,
    )

