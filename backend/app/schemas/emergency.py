"""Emergency contact, SOS trigger, and alert schemas."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class EmergencyContactCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    relationship_label: str = Field(default="Family", max_length=80)
    phone: str = Field(..., min_length=6, max_length=32)
    email: Optional[EmailStr] = None
    priority_order: int = Field(default=1, ge=1, le=20)
    is_primary: bool = False


class EmergencyContactOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    name: str
    relationship_label: str
    phone: str
    email: Optional[str]
    priority_order: int
    is_primary: bool
    created_at: datetime


class EmergencyTriggerRequest(BaseModel):
    reason: str = Field(default="Manual SOS button pressed", max_length=500)
    trigger_phrase: Optional[str] = Field(default=None, max_length=255)
    location_hint: Optional[str] = Field(default=None, max_length=255)


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    alert_type: str
    severity: str
    title: str
    message: str
    trigger_phrase: Optional[str]
    status: str
    notification_status: str
    is_simulated: bool
    resolved_at: Optional[datetime]
    created_at: datetime


class EmergencyTriggerResponse(BaseModel):
    alert: AlertOut
    emergency_number: str = "112"
    instructions: List[str]
    notification_label: str
    is_simulated: bool
    contacts_notified: List[str]

