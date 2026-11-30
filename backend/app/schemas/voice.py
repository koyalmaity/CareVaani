"""Demo voice/text assistant and conversation history schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

_LANGUAGE_MAP = {
    "en": "en-IN",
    "en-in": "en-IN",
    "hi": "hi-IN",
    "hi-in": "hi-IN",
    "mr": "mr-IN",
    "mr-in": "mr-IN",
}


class ConversationHistoryTurn(BaseModel):
    sender: Literal["user", "assistant"] = "user"
    content: str = Field(..., min_length=1, max_length=2000)
    language: Optional[str] = None


class AssistantMessageRequest(BaseModel):
    request_id: Optional[str] = Field(default=None, max_length=128)
    user_id: Optional[int] = None
    text: Optional[str] = Field(default=None, max_length=2000)
    message: Optional[str] = Field(default=None, max_length=2000)
    language: Literal["en-IN", "hi-IN", "mr-IN"] = "en-IN"
    conversation_id: Optional[int] = None
    history: Optional[List[ConversationHistoryTurn]] = None
    include_audio: bool = False

    @model_validator(mode="before")
    @classmethod
    def normalize_fields(cls, data: Any) -> Any:
        if isinstance(data, dict):
            normalized = dict(data)
            if not normalized.get("text") and normalized.get("message"):
                normalized["text"] = normalized["message"]
            raw_lang = str(normalized.get("language") or "en-IN").strip().lower()
            if raw_lang in _LANGUAGE_MAP:
                normalized["language"] = _LANGUAGE_MAP[raw_lang]
            return normalized
        return data

    @model_validator(mode="after")
    def require_text(self) -> "AssistantMessageRequest":
        cleaned = (self.text or self.message or "").strip()
        if not cleaned:
            raise ValueError("Please provide a non-empty text or message.")
        self.text = cleaned
        return self


class AssistantMessageResponse(BaseModel):
    request_id: str = ""
    response_id: str = ""
    conversation_id: int
    answer: str = ""
    reply_text: str
    language: str
    knowledge_found: bool = False
    source: Optional[str] = "demo_assistant"
    fallback_used: bool = False
    intent: str = "general"
    mode: str = "demo_assistant"
    is_emergency: bool = False
    requires_confirmation: bool = False
    suggested_action: Optional[Dict[str, Any]] = None
    action_executed: Optional[Dict[str, Any]] = None
    emergency_details: Optional[Dict[str, Any]] = None
    disclaimer: Optional[str] = None
    reply_audio_b64: Optional[str] = None
    audio_mime: Optional[str] = None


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

