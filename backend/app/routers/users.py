"""User profile, health profile, and activity router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.audit_log import AuditLog
from app.models.health_profile import HealthProfile
from app.models.profile import Profile
from app.models.user import User
from app.schemas.user import (
    HealthProfileOut,
    HealthProfileUpdate,
    ProfileOut,
    ProfileUpdate,
)
from app.security.authentication import get_current_user

router = APIRouter(prefix="/api/users", tags=["Users & Profiles"])


@router.get("/profile", response_model=ProfileOut)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if not profile:
        profile = Profile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.put("/profile", response_model=ProfileOut)
def update_my_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(Profile).filter(Profile.user_id == current_user.id).first()
    if not profile:
        profile = Profile(user_id=current_user.id)
        db.add(profile)

    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()

    for field in [
        "preferred_language",
        "age",
        "phone",
        "city",
        "voice_speed",
        "high_contrast",
        "large_text",
        "notify_medicines",
        "notify_tasks",
        "notify_appointments",
        "notify_family_on_sos",
    ]:
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)

    db.commit()
    db.refresh(profile)
    if payload.preferred_language is not None:
        from app.services.proactive_sync import sync_user_proactive
        sync_user_proactive(db, current_user.id)
    return profile


@router.get("/health-profile", response_model=HealthProfileOut)
def get_health_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    hp = db.query(HealthProfile).filter(HealthProfile.user_id == current_user.id).first()
    if not hp:
        hp = HealthProfile(user_id=current_user.id)
        db.add(hp)
        db.commit()
        db.refresh(hp)
    return hp


@router.put("/health-profile", response_model=HealthProfileOut)
def update_health_profile(
    payload: HealthProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    hp = db.query(HealthProfile).filter(HealthProfile.user_id == current_user.id).first()
    if not hp:
        hp = HealthProfile(user_id=current_user.id)
        db.add(hp)

    for field in [
        "blood_group",
        "allergies",
        "chronic_conditions",
        "primary_doctor_name",
        "primary_doctor_phone",
        "notes",
    ]:
        val = getattr(payload, field)
        if val is not None:
            setattr(hp, field, val.strip() if isinstance(val, str) else val)

    db.commit()
    db.refresh(hp)
    return hp


@router.get("/activity")
def get_recent_activity(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.user_id == current_user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(25)
        .all()
    )
    return [
        {
            "id": l.id,
            "action": l.action,
            "resource_type": l.resource_type,
            "details": l.details,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]

