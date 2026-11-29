"""Family invite, consent permissions, and dashboard schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class FamilyInviteCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    invited_email: EmailStr
    relationship_label: str = Field(default="Child", max_length=80)


class FamilyJoinRequest(BaseModel):
    invite_code: str = Field(..., min_length=4, max_length=64)


class AccessPermissionUpdate(BaseModel):
    can_view_medicines: Optional[bool] = None
    can_view_tasks: Optional[bool] = None
    can_view_appointments: Optional[bool] = None
    can_view_alerts: Optional[bool] = None
    can_view_activity: Optional[bool] = None
    can_view_health_profile: Optional[bool] = None
    consent_given: Optional[bool] = None


class AccessPermissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    elder_user_id: int
    family_member_id: int
    can_view_medicines: bool
    can_view_tasks: bool
    can_view_appointments: bool
    can_view_alerts: bool
    can_view_activity: bool
    can_view_health_profile: bool
    consent_given: bool
    consent_timestamp: Optional[datetime]
    updated_at: datetime


class FamilyMemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    elder_user_id: int
    family_user_id: Optional[int]
    invited_email: str
    name: str
    relationship_label: str
    invite_code: str
    status: str
    created_at: datetime
    permission: Optional[AccessPermissionOut] = None


class FamilyDashboardOut(BaseModel):
    elder_user_id: int
    elder_name: str
    permissions: AccessPermissionOut
    medicine_adherence: Optional[Dict[str, Any]] = None
    upcoming_appointments: Optional[List[Dict[str, Any]]] = None
    pending_tasks: Optional[List[Dict[str, Any]]] = None
    emergency_alerts: Optional[List[Dict[str, Any]]] = None
    recent_activity: Optional[List[Dict[str, Any]]] = None
    health_profile: Optional[Dict[str, Any]] = None

