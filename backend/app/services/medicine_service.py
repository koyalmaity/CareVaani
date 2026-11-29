"""Medicine, schedule, and explicit dose confirmation service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.dose_log import DoseLog
from app.models.medicine import Medicine
from app.models.medicine_schedule import MedicineSchedule
from app.schemas.medicine import (
    DoseConfirmRequest,
    DoseRemindLaterRequest,
    MedicineCreate,
    MedicineUpdate,
)
from app.services.audit_service import record_audit


def list_medicines(db: Session, user_id: int) -> List[Medicine]:
    return (
        db.query(Medicine)
        .filter(Medicine.user_id == user_id)
        .order_by(Medicine.created_at.desc())
        .all()
    )


def get_medicine_for_user(db: Session, medicine_id: int, user_id: int) -> Medicine:
    med = (
        db.query(Medicine)
        .filter(Medicine.id == medicine_id, Medicine.user_id == user_id)
        .first()
    )
    if not med:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medicine not found")
    return med


def create_medicine(db: Session, user_id: int, payload: MedicineCreate) -> Medicine:
    med = Medicine(
        user_id=user_id,
        name=payload.name.strip(),
        dosage=payload.dosage.strip(),
        instructions=payload.instructions.strip() if payload.instructions else None,
        is_active=True,
    )
    db.add(med)
    db.flush()

    for sched in payload.schedules:
        db.add(
            MedicineSchedule(
                medicine_id=med.id,
                time_of_day=sched.time_of_day,
                frequency=sched.frequency,
                days_of_week=sched.days_of_week,
                reminder_enabled=sched.reminder_enabled,
            )
        )

    db.commit()
    db.refresh(med)
    record_audit(
        db,
        action="medicine.created",
        resource_type="medicine",
        user_id=user_id,
        actor_user_id=user_id,
        resource_id=str(med.id),
        details=f"{med.name} ({med.dosage})",
    )
    return med


def update_medicine(
    db: Session, user_id: int, medicine_id: int, payload: MedicineUpdate
) -> Medicine:
    med = get_medicine_for_user(db, medicine_id, user_id)
    if payload.name is not None:
        med.name = payload.name.strip()
    if payload.dosage is not None:
        med.dosage = payload.dosage.strip()
    if payload.instructions is not None:
        med.instructions = payload.instructions.strip() or None
    if payload.is_active is not None:
        med.is_active = payload.is_active

    if payload.schedules is not None:
        db.query(MedicineSchedule).filter(MedicineSchedule.medicine_id == med.id).delete()
        for sched in payload.schedules:
            db.add(
                MedicineSchedule(
                    medicine_id=med.id,
                    time_of_day=sched.time_of_day,
                    frequency=sched.frequency,
                    days_of_week=sched.days_of_week,
                    reminder_enabled=sched.reminder_enabled,
                )
            )

    db.commit()
    db.refresh(med)
    return med


def delete_medicine(db: Session, user_id: int, medicine_id: int) -> None:
    med = get_medicine_for_user(db, medicine_id, user_id)
    db.delete(med)
    db.commit()
    record_audit(
        db,
        action="medicine.deleted",
        resource_type="medicine",
        user_id=user_id,
        actor_user_id=user_id,
        resource_id=str(medicine_id),
    )


def confirm_dose(
    db: Session, user_id: int, medicine_id: int, payload: DoseConfirmRequest
) -> DoseLog:
    """Explicitly confirm a dose was taken. Rejects implicit/automatic confirmation."""
    if not payload.confirmed_by_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dose cannot be marked as taken automatically without explicit user confirmation.",
        )

    med = get_medicine_for_user(db, medicine_id, user_id)
    now = datetime.now(timezone.utc)

    # If there is an existing pending/snoozed dose log for today, confirm it; otherwise create one.
    existing: Optional[DoseLog] = (
        db.query(DoseLog)
        .filter(
            DoseLog.medicine_id == med.id,
            DoseLog.user_id == user_id,
            DoseLog.status.in_(["pending", "snoozed"]),
        )
        .order_by(DoseLog.created_at.desc())
        .first()
    )

    if existing:
        existing.status = "taken"
        existing.confirmed_at = now
        if payload.notes:
            existing.notes = payload.notes
        log = existing
    else:
        log = DoseLog(
            medicine_id=med.id,
            schedule_id=payload.schedule_id,
            user_id=user_id,
            scheduled_for=now,
            status="taken",
            confirmed_at=now,
            notes=payload.notes,
        )
        db.add(log)

    if payload.schedule_id:
        sched = (
            db.query(MedicineSchedule)
            .filter(
                MedicineSchedule.id == payload.schedule_id,
                MedicineSchedule.medicine_id == med.id,
            )
            .first()
        )
        if sched:
            sched.snoozed_until = None

    db.commit()
    db.refresh(log)
    return log


def remind_later(
    db: Session, user_id: int, medicine_id: int, payload: DoseRemindLaterRequest
) -> DoseLog:
    """Snooze a medicine reminder without ever marking the dose as taken."""
    med = get_medicine_for_user(db, medicine_id, user_id)
    now = datetime.now(timezone.utc)
    snooze_until = now + timedelta(minutes=payload.delay_minutes)

    if payload.schedule_id:
        sched = (
            db.query(MedicineSchedule)
            .filter(
                MedicineSchedule.id == payload.schedule_id,
                MedicineSchedule.medicine_id == med.id,
            )
            .first()
        )
        if sched:
            sched.snoozed_until = snooze_until

    log = DoseLog(
        medicine_id=med.id,
        schedule_id=payload.schedule_id,
        user_id=user_id,
        scheduled_for=snooze_until,
        status="snoozed",
        confirmed_at=None,
        notes=payload.notes or f"Remind later in {payload.delay_minutes} minutes",
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def list_dose_logs(db: Session, user_id: int, limit: int = 50) -> List[DoseLog]:
    return (
        db.query(DoseLog)
        .filter(DoseLog.user_id == user_id)
        .order_by(DoseLog.created_at.desc())
        .limit(limit)
        .all()
    )


def get_upcoming_medicine_reminders(db: Session, user_id: int) -> List[dict]:
    """Return active medicine schedules ordered by time_of_day for quick display."""
    medicines = (
        db.query(Medicine)
        .filter(Medicine.user_id == user_id, Medicine.is_active.is_(True))
        .all()
    )
    items: List[dict] = []
    for med in medicines:
        for sched in med.schedules:
            if not sched.reminder_enabled:
                continue
            items.append(
                {
                    "medicine_id": med.id,
                    "schedule_id": sched.id,
                    "medicine_name": med.name,
                    "dosage": med.dosage,
                    "instructions": med.instructions,
                    "time_of_day": sched.time_of_day,
                    "frequency": sched.frequency,
                    "snoozed_until": sched.snoozed_until.isoformat() if sched.snoozed_until else None,
                }
            )
    items.sort(key=lambda x: x["time_of_day"])
    return items

