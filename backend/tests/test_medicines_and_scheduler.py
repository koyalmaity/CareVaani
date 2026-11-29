"""Tests for medicine CRUD, validation, explicit dose confirmation, and no auto-marking."""

from datetime import datetime, timezone

from sqlalchemy.orm import sessionmaker

from app.models.dose_log import DoseLog
from app.models.medicine import Medicine
from app.models.medicine_schedule import MedicineSchedule
from app.scheduler import reminder_scheduler
from tests.helpers import register_user


def test_medicine_crud_and_validation(client):
    auth = register_user(client, "mohan@example.com", "Mohan Lal")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    # Validation: missing dosage should fail 422
    bad_res = client.post(
        "/api/medicines",
        json={"name": "Amlodipine", "schedules": [{"time_of_day": "08:00"}]},
        headers=headers,
    )
    assert bad_res.status_code == 422

    # Validation: invalid time format should fail 422
    bad_time = client.post(
        "/api/medicines",
        json={
            "name": "Amlodipine",
            "dosage": "5mg",
            "schedules": [{"time_of_day": "25:99"}],
        },
        headers=headers,
    )
    assert bad_time.status_code == 422

    # Create
    create_res = client.post(
        "/api/medicines",
        json={
            "name": "Amlodipine",
            "dosage": "5 mg",
            "instructions": "After breakfast",
            "schedules": [{"time_of_day": "08:00", "frequency": "daily"}],
        },
        headers=headers,
    )
    assert create_res.status_code == 201
    med = create_res.json()
    med_id = med["id"]
    assert med["dosage"] == "5 mg"

    # Update
    upd = client.put(
        f"/api/medicines/{med_id}",
        json={"dosage": "10 mg"},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["dosage"] == "10 mg"

    # List
    lst = client.get("/api/medicines", headers=headers)
    assert lst.status_code == 200
    assert len(lst.json()) == 1

    # Delete
    del_res = client.delete(f"/api/medicines/{med_id}", headers=headers)
    assert del_res.status_code == 204


def test_no_automatic_dose_marking_and_explicit_confirm(client):
    auth = register_user(client, "sita@example.com", "Sita Devi")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    med = client.post(
        "/api/medicines",
        json={
            "name": "Metformin",
            "dosage": "500 mg",
            "schedules": [{"time_of_day": "08:00", "frequency": "daily"}],
        },
        headers=headers,
    ).json()
    med_id = med["id"]
    sched_id = med["schedules"][0]["id"]

    # Reject implicit / non-explicit confirmation
    reject = client.post(
        f"/api/medicines/{med_id}/confirm",
        json={"schedule_id": sched_id, "confirmed_by_user": False},
        headers=headers,
    )
    assert reject.status_code == 400

    # Snooze / remind later must NOT mark dose as taken
    snooze = client.post(
        f"/api/medicines/{med_id}/remind-later",
        json={"schedule_id": sched_id, "delay_minutes": 15},
        headers=headers,
    )
    assert snooze.status_code == 200
    assert snooze.json()["status"] == "snoozed"
    assert snooze.json()["confirmed_at"] is None

    # Explicit confirmation marks dose as taken
    confirm = client.post(
        f"/api/medicines/{med_id}/confirm",
        json={"schedule_id": sched_id, "confirmed_by_user": True},
        headers=headers,
    )
    assert confirm.status_code == 200
    assert confirm.json()["status"] == "taken"
    assert confirm.json()["confirmed_at"] is not None


def test_scheduler_creates_pending_dose_never_taken(client, db_session):
    auth = register_user(client, "hari@example.com", "Hari Prasad")
    user_id = auth["user"]["id"]
    now_hhmm = datetime.now(timezone.utc).strftime("%H:%M")

    med = Medicine(user_id=user_id, name="BP Pill", dosage="5 mg")
    db_session.add(med)
    db_session.flush()
    db_session.add(MedicineSchedule(medicine_id=med.id, time_of_day=now_hhmm, reminder_enabled=True))
    db_session.commit()

    reminder_scheduler.SessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=db_session.get_bind(), future=True
    )
    reminder_scheduler.check_due_reminders()

    logs = db_session.query(DoseLog).filter(DoseLog.medicine_id == med.id).all()
    assert len(logs) == 1
    assert logs[0].status == "pending"
    assert logs[0].confirmed_at is None

