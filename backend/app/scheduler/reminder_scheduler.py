"""Background reminder scheduler using APScheduler.

Creates pending dose reminders (NEVER auto-marks doses as taken) and records
due task/appointment reminder alerts.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from apscheduler.schedulers.background import BackgroundScheduler

from app.database import SessionLocal
from app.models.alert import Alert
from app.models.appointment import Appointment
from app.models.dose_log import DoseLog
from app.models.medicine import Medicine
from app.models.medicine_schedule import MedicineSchedule
from app.models.task import Task

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def check_due_reminders() -> None:
    """Periodic job creating due reminder notifications without auto-completing anything."""
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        current_hhmm = now.strftime("%H:%M")

        # 1. Check medicine schedules matching current HH:MM
        schedules = (
            db.query(MedicineSchedule)
            .join(Medicine)
            .filter(
                MedicineSchedule.reminder_enabled.is_(True),
                Medicine.is_active.is_(True),
            )
            .all()
        )
        for sched in schedules:
            if sched.snoozed_until and sched.snoozed_until > now:
                continue
            if sched.time_of_day != current_hhmm:
                continue
            if sched.last_reminded_at and (now - sched.last_reminded_at).total_seconds() < 120:
                continue

            # Create a PENDING dose log (never 'taken') and reminder alert
            db.add(
                DoseLog(
                    medicine_id=sched.medicine_id,
                    schedule_id=sched.id,
                    user_id=sched.medicine.user_id,
                    scheduled_for=now,
                    status="pending",
                    confirmed_at=None,
                    notes="Scheduled reminder generated; awaiting user confirmation.",
                )
            )
            db.add(
                Alert(
                    user_id=sched.medicine.user_id,
                    alert_type="medicine_reminder",
                    severity="medium",
                    title=f"Medicine Reminder: {sched.medicine.name}",
                    message=f"Time to take {sched.medicine.name} ({sched.medicine.dosage}). Please confirm after taking it.",
                    status="active",
                    notification_status="In-app reminder generated",
                    is_simulated=True,
                )
            )
            sched.last_reminded_at = now

        # 2. Check due task reminders
        due_tasks = (
            db.query(Task)
            .filter(
                Task.status == "pending",
                Task.reminder_sent.is_(False),
                Task.reminder_at.is_not(None),
                Task.reminder_at <= now,
            )
            .all()
        )
        for task in due_tasks:
            db.add(
                Alert(
                    user_id=task.user_id,
                    alert_type="task_reminder",
                    severity="low",
                    title=f"Task Reminder: {task.title}",
                    message=task.description or f"Reminder for task: {task.title}",
                    status="active",
                    notification_status="In-app reminder generated",
                    is_simulated=True,
                )
            )
            task.reminder_sent = True

        # 3. Check due appointment reminders
        due_appts = (
            db.query(Appointment)
            .filter(
                Appointment.status == "upcoming",
                Appointment.reminder_sent.is_(False),
                Appointment.reminder_at.is_not(None),
                Appointment.reminder_at <= now,
            )
            .all()
        )
        for appt in due_appts:
            db.add(
                Alert(
                    user_id=appt.user_id,
                    alert_type="appointment_reminder",
                    severity="medium",
                    title=f"Appointment Reminder: {appt.title}",
                    message=f"Upcoming visit with {appt.doctor_name or 'your doctor'} at {appt.appointment_at.strftime('%d %b %Y %H:%M')}.",
                    status="active",
                    notification_status="In-app reminder generated",
                    is_simulated=True,
                )
            )
            appt.reminder_sent = True

        db.commit()
    except Exception as exc:
        logger.warning("Scheduler reminder check error: %s", exc)
        db.rollback()
    finally:
        db.close()


def start_scheduler() -> None:
    """Start APScheduler background worker if not already running."""
    global _scheduler
    if _scheduler is None:
        _scheduler = BackgroundScheduler(timezone="UTC")
        _scheduler.add_job(check_due_reminders, "interval", seconds=60, id="carevaani_reminders")
        _scheduler.start()
        logger.info("CareVaani APScheduler started.")


def stop_scheduler() -> None:
    """Gracefully shut down APScheduler."""
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("CareVaani APScheduler stopped.")

