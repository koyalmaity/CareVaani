"""Medicine schedule database model."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MedicineSchedule(Base):
    """Recurring reminder schedule for a medicine."""

    __tablename__ = "medicine_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    medicine_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("medicines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    time_of_day: Mapped[str] = mapped_column(String(10), nullable=False)  # HH:MM (24-hr)
    frequency: Mapped[str] = mapped_column(String(50), nullable=False, default="daily")
    days_of_week: Mapped[str] = mapped_column(
        String(50), nullable=False, default="mon,tue,wed,thu,fri,sat,sun"
    )
    reminder_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    snoozed_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_reminded_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    medicine = relationship("Medicine", back_populates="schedules")
    dose_logs = relationship("DoseLog", back_populates="schedule")

