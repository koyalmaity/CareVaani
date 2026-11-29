"""Family invitation, consent management, and permission-filtered dashboard service."""

from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import Dict, List

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.access_permission import AccessPermission
from app.models.alert import Alert
from app.models.appointment import Appointment
from app.models.audit_log import AuditLog
from app.models.dose_log import DoseLog
from app.models.family_member import FamilyMember
from app.models.health_profile import HealthProfile
from app.models.medicine import Medicine
from app.models.task import Task
from app.models.user import User
from app.schemas.family import AccessPermissionUpdate, FamilyInviteCreate
from app.security.permissions import get_authorized_family_link
from app.services.audit_service import record_audit


def invite_family_member(
    db: Session, elder_user: User, payload: FamilyInviteCreate
) -> FamilyMember:
    if elder_user.role != "elder":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only elderly users can invite family members to their care circle.",
        )

    existing = (
        db.query(FamilyMember)
        .filter(
            FamilyMember.elder_user_id == elder_user.id,
            FamilyMember.invited_email == payload.invited_email.lower(),
            FamilyMember.status != "revoked",
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A family invite for this email already exists.",
        )

    invite_code = f"CV-{secrets.token_hex(4).upper()}"
    member = FamilyMember(
        elder_user_id=elder_user.id,
        invited_email=payload.invited_email.lower(),
        name=payload.name.strip(),
        relationship_label=payload.relationship_label.strip(),
        invite_code=invite_code,
        status="pending",
    )
    db.add(member)
    db.flush()

    # Default granular consent record
    perm = AccessPermission(
        elder_user_id=elder_user.id,
        family_member_id=member.id,
        can_view_medicines=True,
        can_view_tasks=True,
        can_view_appointments=True,
        can_view_alerts=True,
        can_view_activity=False,
        can_view_health_profile=False,
        consent_given=True,
        consent_timestamp=datetime.now(timezone.utc),
    )
    db.add(perm)
    db.commit()
    db.refresh(member)

    record_audit(
        db,
        action="family.invited",
        resource_type="family_member",
        user_id=elder_user.id,
        actor_user_id=elder_user.id,
        resource_id=str(member.id),
        details=f"Invited {member.invited_email} ({member.relationship_label})",
    )
    return member


def join_by_invite_code(db: Session, family_user: User, invite_code: str) -> FamilyMember:
    link = (
        db.query(FamilyMember)
        .filter(FamilyMember.invite_code == invite_code.strip().upper())
        .first()
    )
    if not link or link.status == "revoked":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Valid invite code not found.",
        )
    if link.elder_user_id == family_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot join your own elder account as a family member.",
        )

    link.family_user_id = family_user.id
    link.status = "active"
    db.commit()
    db.refresh(link)

    record_audit(
        db,
        action="family.joined",
        resource_type="family_member",
        user_id=link.elder_user_id,
        actor_user_id=family_user.id,
        resource_id=str(link.id),
        details=f"Family member {family_user.email} accepted invite {link.invite_code}",
    )
    return link


def list_family_members_for_elder(db: Session, elder_user_id: int) -> List[FamilyMember]:
    return (
        db.query(FamilyMember)
        .filter(FamilyMember.elder_user_id == elder_user_id)
        .order_by(FamilyMember.created_at.desc())
        .all()
    )


def list_connected_elders_for_family(db: Session, family_user_id: int) -> List[dict]:
    links = (
        db.query(FamilyMember)
        .filter(
            FamilyMember.family_user_id == family_user_id,
            FamilyMember.status == "active",
        )
        .all()
    )
    results = []
    for link in links:
        elder = db.query(User).filter(User.id == link.elder_user_id).first()
        if elder:
            results.append(
                {
                    "elder_user_id": elder.id,
                    "elder_name": elder.full_name,
                    "relationship_label": link.relationship_label,
                    "consent_given": bool(link.permission and link.permission.consent_given),
                }
            )
    return results


def update_family_permissions(
    db: Session,
    elder_user: User,
    family_member_id: int,
    payload: AccessPermissionUpdate,
) -> AccessPermission:
    member = (
        db.query(FamilyMember)
        .filter(
            FamilyMember.id == family_member_id,
            FamilyMember.elder_user_id == elder_user.id,
        )
        .first()
    )
    if not member or not member.permission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Family member not found")

    perm = member.permission
    for field in [
        "can_view_medicines",
        "can_view_tasks",
        "can_view_appointments",
        "can_view_alerts",
        "can_view_activity",
        "can_view_health_profile",
        "consent_given",
    ]:
        val = getattr(payload, field)
        if val is not None:
            setattr(perm, field, val)

    if payload.consent_given is not None:
        perm.consent_timestamp = datetime.now(timezone.utc) if payload.consent_given else None

    db.commit()
    db.refresh(perm)

    record_audit(
        db,
        action="family.permissions_updated",
        resource_type="access_permission",
        user_id=elder_user.id,
        actor_user_id=elder_user.id,
        resource_id=str(perm.id),
        details=f"consent_given={perm.consent_given}",
    )
    return perm


def revoke_family_member(db: Session, elder_user: User, family_member_id: int) -> None:
    member = (
        db.query(FamilyMember)
        .filter(
            FamilyMember.id == family_member_id,
            FamilyMember.elder_user_id == elder_user.id,
        )
        .first()
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Family member not found")
    member.status = "revoked"
    if member.permission:
        member.permission.consent_given = False
    db.commit()
    record_audit(
        db,
        action="family.revoked",
        resource_type="family_member",
        user_id=elder_user.id,
        actor_user_id=elder_user.id,
        resource_id=str(member.id),
    )


def get_family_dashboard_for_elder(
    db: Session, family_user: User, elder_user_id: int
) -> Dict:
    """Strictly enforce backend consent & granular permissions before returning elder data."""
    _, perm = get_authorized_family_link(db, family_user, elder_user_id)
    elder = db.query(User).filter(User.id == elder_user_id).first()
    if not elder:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Elder account not found")

    data: Dict = {
        "elder_user_id": elder.id,
        "elder_name": elder.full_name,
        "permissions": perm,
        "medicine_adherence": None,
        "upcoming_appointments": None,
        "pending_tasks": None,
        "emergency_alerts": None,
        "recent_activity": None,
        "health_profile": None,
    }

    if perm.can_view_medicines:
        meds = (
            db.query(Medicine)
            .filter(Medicine.user_id == elder.id, Medicine.is_active.is_(True))
            .all()
        )
        logs = (
            db.query(DoseLog)
            .filter(DoseLog.user_id == elder.id)
            .order_by(DoseLog.created_at.desc())
            .limit(30)
            .all()
        )
        taken_count = sum(1 for l in logs if l.status == "taken")
        snoozed_count = sum(1 for l in logs if l.status == "snoozed")
        total_logs = len(logs)
        adherence_rate = round((taken_count / total_logs) * 100, 1) if total_logs > 0 else None
        data["medicine_adherence"] = {
            "active_medicines_count": len(meds),
            "medicines": [
                {
                    "id": m.id,
                    "name": m.name,
                    "dosage": m.dosage,
                    "times": [s.time_of_day for s in m.schedules],
                }
                for m in meds
            ],
            "taken_count": taken_count,
            "snoozed_count": snoozed_count,
            "total_logged": total_logs,
            "adherence_percent": adherence_rate,
        }

    if perm.can_view_appointments:
        appts = (
            db.query(Appointment)
            .filter(Appointment.user_id == elder.id, Appointment.status == "upcoming")
            .order_by(Appointment.appointment_at.asc())
            .limit(10)
            .all()
        )
        data["upcoming_appointments"] = [
            {
                "id": a.id,
                "title": a.title,
                "doctor_name": a.doctor_name,
                "clinic_location": a.clinic_location,
                "appointment_at": a.appointment_at.isoformat(),
                "status": a.status,
            }
            for a in appts
        ]

    if perm.can_view_tasks:
        tasks = (
            db.query(Task)
            .filter(Task.user_id == elder.id, Task.status == "pending")
            .order_by(Task.due_at.asc().nullslast())
            .limit(15)
            .all()
        )
        data["pending_tasks"] = [
            {
                "id": t.id,
                "title": t.title,
                "category": t.category,
                "due_at": t.due_at.isoformat() if t.due_at else None,
                "status": t.status,
            }
            for t in tasks
        ]

    if perm.can_view_alerts:
        alerts = (
            db.query(Alert)
            .filter(Alert.user_id == elder.id)
            .order_by(Alert.created_at.desc())
            .limit(10)
            .all()
        )
        data["emergency_alerts"] = [
            {
                "id": al.id,
                "alert_type": al.alert_type,
                "severity": al.severity,
                "title": al.title,
                "message": al.message,
                "status": al.status,
                "is_simulated": al.is_simulated,
                "notification_status": al.notification_status,
                "created_at": al.created_at.isoformat(),
            }
            for al in alerts
        ]

    if perm.can_view_activity:
        logs = (
            db.query(AuditLog)
            .filter(AuditLog.user_id == elder.id)
            .order_by(AuditLog.created_at.desc())
            .limit(15)
            .all()
        )
        data["recent_activity"] = [
            {
                "id": log.id,
                "action": log.action,
                "resource_type": log.resource_type,
                "details": log.details,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ]

    if perm.can_view_health_profile:
        hp = db.query(HealthProfile).filter(HealthProfile.user_id == elder.id).first()
        if hp:
            data["health_profile"] = {
                "blood_group": hp.blood_group,
                "allergies": hp.allergies,
                "chronic_conditions": hp.chronic_conditions,
                "primary_doctor_name": hp.primary_doctor_name,
                "primary_doctor_phone": hp.primary_doctor_phone,
            }

    return data

