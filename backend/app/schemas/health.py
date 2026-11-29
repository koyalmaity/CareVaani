"""Basic non-diagnostic health symptom reporting schemas."""

from __future__ import annotations

from typing import List, Literal

from pydantic import BaseModel, Field


class HealthComplaintRequest(BaseModel):
    symptoms: str = Field(..., min_length=2, max_length=1500)
    severity: Literal["mild", "moderate", "severe"] = "mild"
    language: Literal["en-IN", "hi-IN", "mr-IN"] = "en-IN"


class HealthGuidanceResponse(BaseModel):
    is_emergency: bool
    guidance: str
    recommended_steps: List[str]
    disclaimer: str
    emergency_number: str = "112"
    alert_recorded: bool = False

