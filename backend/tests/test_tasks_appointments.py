"""Tests for task CRUD and appointment CRUD."""

from datetime import datetime, timedelta, timezone

from tests.helpers import register_user


def test_task_crud_and_completion(client):
    auth = register_user(client, "taskuser@example.com", "Ramesh Rao")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    res = client.post(
        "/api/tasks",
        json={"title": "Evening walk", "description": "20 minutes", "category": "wellness"},
        headers=headers,
    )
    assert res.status_code == 201
    task_id = res.json()["id"]
    assert res.json()["status"] == "pending"

    upd = client.put(
        f"/api/tasks/{task_id}",
        json={"title": "Morning walk"},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["title"] == "Morning walk"

    done = client.post(f"/api/tasks/{task_id}/complete", headers=headers)
    assert done.status_code == 200
    assert done.json()["status"] == "completed"
    assert done.json()["completed_at"] is not None

    del_res = client.delete(f"/api/tasks/{task_id}", headers=headers)
    assert del_res.status_code == 204


def test_appointment_crud(client):
    auth = register_user(client, "apptuser@example.com", "Meena Joshi")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}
    appt_time = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()

    res = client.post(
        "/api/appointments",
        json={
            "title": "Cardiology Follow-up",
            "doctor_name": "Dr. Kulkarni",
            "clinic_location": "Ruby Hall",
            "appointment_at": appt_time,
        },
        headers=headers,
    )
    assert res.status_code == 201
    appt_id = res.json()["id"]

    upd = client.put(
        f"/api/appointments/{appt_id}",
        json={"status": "completed"},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "completed"

    lst = client.get("/api/appointments", headers=headers)
    assert lst.status_code == 200
    assert len(lst.json()) == 1

    del_res = client.delete(f"/api/appointments/{appt_id}", headers=headers)
    assert del_res.status_code == 204

