"""Medicine, schedule, and dose confirmation schemas."""

from __future__ import annotations

import re
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

TIME_REGEX = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class MedicineScheduleCreate(BaseModel):
    time_of_day: str = Field(..., description="24-hour HH:MM format, e.g., 08:00")
    frequency: str = Field(default="daily", max_length=50)
    days_of_week: str = Field(default="mon,tue,wed,thu,fri,sat,sun", max_length=50)
    reminder_enabled: bool = True

    @field_validator("time_of_day")
    @classmethod
    def validate_time(cls, v: str) -> str:
        if not TIME_REGEX.match(v.strip()):
            raise ValueError("time_of_day must be in HH:MM 24-hour format (e.g., 08:00)")
        return v.strip()


class MedicineScheduleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    medicine_id: int
    time_of_day: str
    frequency: str
    days_of_week: str
    reminder_enabled: bool
    snoozed_until: Optional[datetime]
    last_reminded_at: Optional[datetime]


class MedicineCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    dosage: str = Field(..., min_length=1, max_length=100)
    instructions: Optional[str] = Field(default=None, max_length=500)
    schedules: List[MedicineScheduleCreate] = Field(default_factory=list)


class MedicineUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    dosage: Optional[str] = Field(default=None, min_length=1, max_length=100)
    instructions: Optional[str] = Field(default=None, max_length=500)
    is_active: Optional[bool] = None
    schedules: Optional[List[MedicineScheduleCreate]] = None


class MedicineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    dosage: str
    instructions: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    schedules: List[MedicineScheduleOut] = Field(default_factory=list)


class DoseConfirmRequest(BaseModel):
    schedule_id: Optional[int] = None
    notes: Optional[str] = Field(default=None, max_length=300)
    confirmed_by_user: bool = Field(
        ...,
        description="Must be explicitly true; CareVaani never auto-marks doses as taken.",
    )


class DoseRemindLaterRequest(BaseModel):
    schedule_id: Optional[int] = None
    delay_minutes: int = Field(default=15, ge=5, le=240)
    notes: Optional[str] = Field(default=None, max_length=300)


class DoseLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    medicine_id: int
    schedule_id: Optional[int]
    user_id: int
    scheduled_for: datetime
    status: str
    confirmed_at: Optional[datetime]
    notes: Optional[str]
    created_at: datetime

