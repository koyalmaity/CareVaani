"""Medical appointment CRUD service."""

from __future__ import annotations

from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.appointment import Appointment
from app.schemas.appointment import AppointmentCreate, AppointmentUpdate


def list_appointments(
    db: Session, user_id: int, status_filter: Optional[str] = None
) -> List[Appointment]:
    query = db.query(Appointment).filter(Appointment.user_id == user_id)
    if status_filter:
        query = query.filter(Appointment.status == status_filter)
    return query.order_by(Appointment.appointment_at.asc()).all()


def get_appointment_for_user(db: Session, appointment_id: int, user_id: int) -> Appointment:
    appt = (
        db.query(Appointment)
        .filter(Appointment.id == appointment_id, Appointment.user_id == user_id)
        .first()
    )
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    return appt


def create_appointment(db: Session, user_id: int, payload: AppointmentCreate) -> Appointment:
    appt = Appointment(
        user_id=user_id,
        title=payload.title.strip(),
        doctor_name=payload.doctor_name.strip() if payload.doctor_name else None,
        clinic_location=payload.clinic_location.strip() if payload.clinic_location else None,
        appointment_at=payload.appointment_at,
        reminder_at=payload.reminder_at,
        notes=payload.notes.strip() if payload.notes else None,
        status="upcoming",
    )
    db.add(appt)
    db.commit()
    db.refresh(appt)
    return appt


def update_appointment(
    db: Session, user_id: int, appointment_id: int, payload: AppointmentUpdate
) -> Appointment:
    appt = get_appointment_for_user(db, appointment_id, user_id)
    if payload.title is not None:
        appt.title = payload.title.strip()
    if payload.doctor_name is not None:
        appt.doctor_name = payload.doctor_name.strip() or None
    if payload.clinic_location is not None:
        appt.clinic_location = payload.clinic_location.strip() or None
    if payload.appointment_at is not None:
        appt.appointment_at = payload.appointment_at
    if payload.reminder_at is not None:
        appt.reminder_at = payload.reminder_at
        appt.reminder_sent = False
    if payload.notes is not None:
        appt.notes = payload.notes.strip() or None
    if payload.status is not None:
        appt.status = payload.status

    db.commit()
    db.refresh(appt)
    return appt


def delete_appointment(db: Session, user_id: int, appointment_id: int) -> None:
    appt = get_appointment_for_user(db, appointment_id, user_id)
    db.delete(appt)
    db.commit()

