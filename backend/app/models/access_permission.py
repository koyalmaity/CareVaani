"""Access permission & elder consent database model."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AccessPermission(Base):
    """Granular consent controls set by the elderly user for a family member."""

    __tablename__ = "access_permissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    elder_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    family_member_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("family_members.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    can_view_medicines: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    can_view_tasks: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    can_view_appointments: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    can_view_alerts: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    can_view_activity: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    can_view_health_profile: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    consent_given: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    consent_timestamp: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    elder_user = relationship("User", back_populates="access_permissions")
    family_member = relationship("FamilyMember", back_populates="permission")

