"""Task and appointment action handlers for CareVaani engine."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional, Union

import app.database as database
from app.schemas.task import TaskCreate
from app.services import appointment_service, task_service


def get_pending_tasks(user_id: Union[str, int]) -> List[dict]:
    if not str(user_id).isdigit():
        return []
    db = database.SessionLocal()
    try:
        tasks = task_service.list_tasks(db, int(user_id), status_filter="pending")
        return [
            {
                "id": t.id,
                "title": t.title,
                "category": t.category,
                "due_at": t.due_at.isoformat() if t.due_at else None,
                "status": t.status,
            }
            for t in tasks
        ]
    finally:
        db.close()


def create_task_record(
    user_id: Union[str, int],
    *,
    title: str,
    description: Optional[str] = None,
    category: str = "general",
    due_at: Optional[datetime] = None,
) -> dict:
    if not str(user_id).isdigit():
        raise ValueError("Numeric user_id is required.")
    db = database.SessionLocal()
    try:
        task = task_service.create_task(
            db,
            int(user_id),
            TaskCreate(
                title=title,
                description=description,
                category=category,
                due_at=due_at,
                reminder_at=due_at,
            ),
        )
        return {"id": task.id, "title": task.title, "status": task.status}
    finally:
        db.close()


def complete_task_record(user_id: Union[str, int], task_id: int) -> dict:
    if not str(user_id).isdigit():
        raise ValueError("Numeric user_id is required.")
    db = database.SessionLocal()
    try:
        task = task_service.complete_task(db, int(user_id), task_id)
        return {
            "id": task.id,
            "title": task.title,
            "status": task.status,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
        }
    finally:
        db.close()


def get_upcoming_appointments(user_id: Union[str, int]) -> List[dict]:
    if not str(user_id).isdigit():
        return []
    db = database.SessionLocal()
    try:
        appts = appointment_service.list_appointments(db, int(user_id), status_filter="upcoming")
        return [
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
    finally:
        db.close()

