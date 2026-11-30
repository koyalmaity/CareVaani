"""Medicine action handlers for CareVaani engine (never assumes dosage or auto-marks taken)."""

from __future__ import annotations

from typing import List, Optional, Union

import app.database as database
from app.schemas.medicine import (
    DoseConfirmRequest,
    DoseRemindLaterRequest,
    MedicineCreate,
    MedicineScheduleCreate,
)
from app.services import medicine_service


def get_user_medicines(user_id: Union[str, int]) -> List[dict]:
    if not str(user_id).isdigit():
        return []
    db = database.SessionLocal()
    try:
        meds = medicine_service.list_medicines(db, int(user_id))
        return [
            {
                "id": m.id,
                "name": m.name,
                "dosage": m.dosage,
                "instructions": m.instructions,
                "is_active": m.is_active,
                "schedules": [
                    {"id": s.id, "time_of_day": s.time_of_day, "frequency": s.frequency}
                    for s in m.schedules
                ],
            }
            for m in meds
        ]
    finally:
        db.close()


def get_upcoming_medicines(user_id: Union[str, int]) -> List[dict]:
    if not str(user_id).isdigit():
        return []
    db = database.SessionLocal()
    try:
        return medicine_service.get_upcoming_medicine_reminders(db, int(user_id))
    finally:
        db.close()


def create_medicine_record(
    user_id: Union[str, int],
    *,
    name: str,
    dosage: str,
    time_of_day: str,
    frequency: str = "daily",
    instructions: Optional[str] = None,
) -> dict:
    """Create a medicine entry only when explicit dosage and time are provided."""
    if not str(user_id).isdigit():
        raise ValueError("Numeric user_id is required.")
    if not dosage or not dosage.strip():
        raise ValueError("Explicit dosage is required; CareVaani never assumes dosage.")

    db = database.SessionLocal()
    try:
        med = medicine_service.create_medicine(
            db,
            int(user_id),
            MedicineCreate(
                name=name,
                dosage=dosage,
                instructions=instructions,
                schedules=[MedicineScheduleCreate(time_of_day=time_of_day, frequency=frequency)],
            ),
        )
        return {"id": med.id, "name": med.name, "dosage": med.dosage}
    finally:
        db.close()


def confirm_medicine_dose(
    user_id: Union[str, int],
    medicine_id: int,
    confirmed_by_user: bool,
    schedule_id: Optional[int] = None,
    notes: Optional[str] = None,
) -> dict:
    """Confirm dose taken ONLY after explicit user confirmation."""
    if not str(user_id).isdigit():
        raise ValueError("Numeric user_id is required.")
    db = database.SessionLocal()
    try:
        log = medicine_service.confirm_dose(
            db,
            int(user_id),
            medicine_id,
            DoseConfirmRequest(
                schedule_id=schedule_id,
                confirmed_by_user=confirmed_by_user,
                notes=notes,
            ),
        )
        return {
            "id": log.id,
            "medicine_id": log.medicine_id,
            "status": log.status,
            "confirmed_at": log.confirmed_at.isoformat() if log.confirmed_at else None,
        }
    finally:
        db.close()


def snooze_medicine_dose(
    user_id: Union[str, int],
    medicine_id: int,
    delay_minutes: int = 15,
    schedule_id: Optional[int] = None,
) -> dict:
    if not str(user_id).isdigit():
        raise ValueError("Numeric user_id is required.")
    db = database.SessionLocal()
    try:
        log = medicine_service.remind_later(
            db,
            int(user_id),
            medicine_id,
            DoseRemindLaterRequest(schedule_id=schedule_id, delay_minutes=delay_minutes),
        )
        return {
            "id": log.id,
            "medicine_id": log.medicine_id,
            "status": log.status,
            "scheduled_for": log.scheduled_for.isoformat(),
        }
    finally:
        db.close()

