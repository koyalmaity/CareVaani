"""Demo voice/text assistant and conversation history schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class AssistantMessageRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    language: Literal["en-IN", "hi-IN", "mr-IN"] = "en-IN"
    conversation_id: Optional[int] = None


class AssistantMessageResponse(BaseModel):
    conversation_id: int
    reply_text: str
    language: str
    mode: str = "demo_assistant"
    is_emergency: bool = False
    requires_confirmation: bool = False
    suggested_action: Optional[Dict[str, Any]] = None
    emergency_details: Optional[Dict[str, Any]] = None
    disclaimer: Optional[str] = None


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    sender: str
    content: str
    language: str
    is_emergency: bool
    created_at: datetime


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    language: str
    created_at: datetime
    updated_at: datetime
    messages: List[MessageOut] = Field(default_factory=list)

