"""Authentication, user, profile, and health profile schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

SupportedLanguage = Literal["en-IN", "hi-IN", "mr-IN"]
UserRole = Literal["elder", "family"]


class UserRegister(BaseModel):
    email: Optional[EmailStr] = None
    identifier: Optional[str] = Field(default=None, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=6, max_length=128)
    role: UserRole = "elder"
    preferred_language: SupportedLanguage = "en-IN"
    phone: Optional[str] = Field(default=None, max_length=32)
    age: Optional[int] = Field(default=None, ge=18, le=120)

    @model_validator(mode="after")
    def check_contact(self):
        if not self.email and not (self.identifier and self.identifier.strip()) and not (
            self.phone and self.phone.strip()
        ):
            raise ValueError("Please provide an email address or phone number.")
        return self


class UserLogin(BaseModel):
    email: Optional[EmailStr] = None
    identifier: Optional[str] = Field(default=None, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)

    @model_validator(mode="after")
    def check_email_or_identifier(self):
        if not self.email and not (self.identifier and self.identifier.strip()):
            raise ValueError("Please provide an email address or phone number.")
        return self


class ForgotPasswordRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=255)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    preferred_language: Optional[SupportedLanguage] = None
    age: Optional[int] = Field(default=None, ge=18, le=120)
    phone: Optional[str] = Field(default=None, max_length=32)
    city: Optional[str] = Field(default=None, max_length=100)
    voice_speed: Optional[float] = Field(default=None, ge=0.5, le=1.5)
    high_contrast: Optional[bool] = None
    large_text: Optional[bool] = None
    notify_medicines: Optional[bool] = None
    notify_tasks: Optional[bool] = None
    notify_appointments: Optional[bool] = None
    notify_family_on_sos: Optional[bool] = None


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    preferred_language: str
    age: Optional[int]
    phone: Optional[str]
    city: Optional[str]
    voice_speed: float
    high_contrast: bool
    large_text: bool
    notify_medicines: bool
    notify_tasks: bool
    notify_appointments: bool
    notify_family_on_sos: bool
    updated_at: datetime


class HealthProfileUpdate(BaseModel):
    blood_group: Optional[str] = Field(default=None, max_length=16)
    allergies: Optional[str] = Field(default=None, max_length=1000)
    chronic_conditions: Optional[str] = Field(default=None, max_length=1000)
    primary_doctor_name: Optional[str] = Field(default=None, max_length=150)
    primary_doctor_phone: Optional[str] = Field(default=None, max_length=32)
    notes: Optional[str] = Field(default=None, max_length=2000)


class HealthProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    blood_group: Optional[str]
    allergies: Optional[str]
    chronic_conditions: Optional[str]
    primary_doctor_name: Optional[str]
    primary_doctor_phone: Optional[str]
    notes: Optional[str]
    updated_at: datetime

