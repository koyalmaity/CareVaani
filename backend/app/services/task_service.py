"""Daily task CRUD service."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.task import Task
from app.schemas.task import TaskCreate, TaskUpdate


def list_tasks(db: Session, user_id: int, status_filter: Optional[str] = None) -> List[Task]:
    query = db.query(Task).filter(Task.user_id == user_id)
    if status_filter:
        query = query.filter(Task.status == status_filter)
    return query.order_by(Task.status.desc(), Task.due_at.asc().nullslast(), Task.created_at.desc()).all()


def get_task_for_user(db: Session, task_id: int, user_id: int) -> Task:
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


def create_task(db: Session, user_id: int, payload: TaskCreate) -> Task:
    task = Task(
        user_id=user_id,
        title=payload.title.strip(),
        description=payload.description.strip() if payload.description else None,
        category=payload.category.strip(),
        due_at=payload.due_at,
        reminder_at=payload.reminder_at,
        status="pending",
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def update_task(db: Session, user_id: int, task_id: int, payload: TaskUpdate) -> Task:
    task = get_task_for_user(db, task_id, user_id)
    if payload.title is not None:
        task.title = payload.title.strip()
    if payload.description is not None:
        task.description = payload.description.strip() or None
    if payload.category is not None:
        task.category = payload.category.strip()
    if payload.due_at is not None:
        task.due_at = payload.due_at
    if payload.reminder_at is not None:
        task.reminder_at = payload.reminder_at
        task.reminder_sent = False
    if payload.status is not None:
        task.status = payload.status
        task.completed_at = datetime.now(timezone.utc) if payload.status == "completed" else None

    db.commit()
    db.refresh(task)
    return task


def complete_task(db: Session, user_id: int, task_id: int) -> Task:
    task = get_task_for_user(db, task_id, user_id)
    task.status = "completed"
    task.completed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, user_id: int, task_id: int) -> None:
    task = get_task_for_user(db, task_id, user_id)
    db.delete(task)
    db.commit()

