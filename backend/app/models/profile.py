"""User profile and preferences model."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Profile(Base):
    """Stores accessibility, language, and notification preferences."""

    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    preferred_language: Mapped[str] = mapped_column(String(16), nullable=False, default="en-IN")
    age: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    voice_speed: Mapped[float] = mapped_column(Float, nullable=False, default=0.95)
    high_contrast: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    large_text: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notify_medicines: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notify_tasks: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notify_appointments: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notify_family_on_sos: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    user = relationship("User", back_populates="profile")

