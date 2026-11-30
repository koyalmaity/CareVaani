"""Medicine CRUD, schedules, explicit dose confirmation, and remind-later router."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.medicine import (
    DoseConfirmRequest,
    DoseLogOut,
    DoseRemindLaterRequest,
    MedicineCreate,
    MedicineOut,
    MedicineUpdate,
)
from app.security.authentication import get_current_user
from app.services import medicine_service
from app.services.proactive_sync import sync_user_proactive

router = APIRouter(prefix="/api/medicines", tags=["Medicines"])


@router.get("", response_model=List[MedicineOut])
def list_medicines(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medicine_service.list_medicines(db, current_user.id)


@router.get("/upcoming")
def upcoming_medicine_reminders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medicine_service.get_upcoming_medicine_reminders(db, current_user.id)


@router.get("/dose-logs", response_model=List[DoseLogOut])
def list_dose_logs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medicine_service.list_dose_logs(db, current_user.id)


@router.post("", response_model=MedicineOut, status_code=status.HTTP_201_CREATED)
def create_medicine(
    payload: MedicineCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    med = medicine_service.create_medicine(db, current_user.id, payload)
    sync_user_proactive(db, current_user.id)
    return med


@router.put("/{medicine_id}", response_model=MedicineOut)
def update_medicine(
    medicine_id: int,
    payload: MedicineUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medicine_service.update_medicine(db, current_user.id, medicine_id, payload)


@router.delete("/{medicine_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_medicine(
    medicine_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    medicine_service.delete_medicine(db, current_user.id, medicine_id)
    return None


@router.post("/{medicine_id}/confirm", response_model=DoseLogOut)
def confirm_dose(
    medicine_id: int,
    payload: DoseConfirmRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medicine_service.confirm_dose(db, current_user.id, medicine_id, payload)


@router.post("/{medicine_id}/remind-later", response_model=DoseLogOut)
def remind_later(
    medicine_id: int,
    payload: DoseRemindLaterRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return medicine_service.remind_later(db, current_user.id, medicine_id, payload)

