"""Keeps ProactiveEngine reminders & family contact names synced with DB state."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.engine.speech.proactive_engine import Reminder
from app.models.appointment import Appointment
from app.models.emergency_contact import EmergencyContact
from app.models.medicine import Medicine
from app.models.user import User
from app.routers import voice_routes


def sync_user_proactive(db: Session, user_id: int) -> None:
    """Sync active medicines, upcoming appointments, and primary contact to ProactiveEngine."""
    engine = voice_routes._engine
    if engine is None or engine.proactive is None:
        return

    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if not user:
        return

    proactive = engine.proactive
    uid = str(user.id)
    lang = user.profile.preferred_language if user.profile else "en-IN"
    proactive.note_interaction(uid, lang)
    if user.role == "elder":
        proactive.add_default_routine(uid)

    primary_ec = (
        db.query(EmergencyContact)
        .filter(EmergencyContact.user_id == user.id)
        .order_by(EmergencyContact.is_primary.desc(), EmergencyContact.priority_order.asc())
        .first()
    )
    if primary_ec:
        proactive.set_family_name(uid, primary_ec.name)

    meds = (
        db.query(Medicine)
        .filter(Medicine.user_id == user.id, Medicine.is_active.is_(True))
        .all()
    )
    for med in meds:
        med_label = f"{med.name} ({med.dosage})"
        for sched in med.schedules:
            if sched.reminder_enabled:
                proactive.add_reminder(
                    Reminder(
                        uid,
                        "medicine",
                        {
                            "hi": f"{med_label} की दवा लेने का समय हो गया है। खाने के बाद ले लीजिए।",
                            "mr": f"{med_label} हे औषध घेण्याची वेळ झाली आहे. कृपया वेळेवर घ्या.",
                            "en": f"It's time for your {med_label} medicine. Please take it now.",
                        },
                        sched.time_of_day,
                        priority=3,
                    )
                )

    appts = (
        db.query(Appointment)
        .filter(Appointment.user_id == user.id, Appointment.status == "upcoming")
        .all()
    )
    for appt in appts:
        doctor = appt.doctor_name or appt.title
        proactive.add_reminder(
            Reminder(
                uid,
                "appointment",
                {
                    "hi": f"आज {doctor} के साथ आपका अपॉइंटमेंट है। समय पर तैयार हो जाइए।",
                    "mr": f"आज {doctor} यांच्यासोबत तुमची भेट आहे. कृपया वेळेवर तयार व्हा.",
                    "en": f"You have an appointment with {doctor} today. Please get ready on time.",
                },
                appt.appointment_at.strftime("%H:%M"),
                on_date=appt.appointment_at.strftime("%Y-%m-%d"),
                priority=3,
            )
        )

