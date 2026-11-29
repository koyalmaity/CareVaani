"""Task management schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    category: str = Field(default="general", max_length=64)
    due_at: Optional[datetime] = None
    reminder_at: Optional[datetime] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    category: Optional[str] = Field(default=None, max_length=64)
    due_at: Optional[datetime] = None
    reminder_at: Optional[datetime] = None
    status: Optional[Literal["pending", "completed"]] = None


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    description: Optional[str]
    category: str
    due_at: Optional[datetime]
    reminder_at: Optional[datetime]
    status: str
    completed_at: Optional[datetime]
    reminder_sent: bool
    created_at: datetime
    updated_at: datetime

