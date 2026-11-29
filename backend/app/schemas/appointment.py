"""Medical appointment schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class AppointmentCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    doctor_name: Optional[str] = Field(default=None, max_length=150)
    clinic_location: Optional[str] = Field(default=None, max_length=255)
    appointment_at: datetime
    reminder_at: Optional[datetime] = None
    notes: Optional[str] = Field(default=None, max_length=1000)


class AppointmentUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    doctor_name: Optional[str] = Field(default=None, max_length=150)
    clinic_location: Optional[str] = Field(default=None, max_length=255)
    appointment_at: Optional[datetime] = None
    reminder_at: Optional[datetime] = None
    notes: Optional[str] = Field(default=None, max_length=1000)
    status: Optional[Literal["upcoming", "completed", "cancelled"]] = None


class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    doctor_name: Optional[str]
    clinic_location: Optional[str]
    appointment_at: datetime
    reminder_at: Optional[datetime]
    notes: Optional[str]
    status: str
    reminder_sent: bool
    created_at: datetime
    updated_at: datetime

