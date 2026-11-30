"""Tests for backend/app/engine/actions (ActionEngine, medicine/task/emergency actions)."""

from __future__ import annotations

import asyncio

import pytest
from fastapi import HTTPException

from app.engine.actions import ActionEngine
from tests.helpers import register_user


def test_action_engine_medicine_task_and_emergency_flows(client):
    auth = register_user(client, "actions_user@example.com", "Kamlesh Gupta", role="elder")
    uid = auth["user"]["id"]
    engine = ActionEngine()

    # Create medicine via action helper (requires explicit dosage)
    from app.engine.actions.medicine_actions import create_medicine_record

    with pytest.raises(ValueError):
        create_medicine_record(uid, name="BP Pill", dosage="", time_of_day="08:00")

    med = create_medicine_record(uid, name="BP Pill", dosage="5 mg", time_of_day="08:00")
    assert med["dosage"] == "5 mg"

    # List & upcoming
    med_list = asyncio.run(engine.execute("medicine.list", uid))
    assert med_list.success is True
    assert len(med_list.data["medicines"]) == 1

    # Explicit confirmation required
    with pytest.raises(HTTPException):
        asyncio.run(
            engine.execute(
                "medicine.confirm",
                uid,
                {"medicine_id": med["id"], "confirmed_by_user": False},
            )
        )

    confirmed = asyncio.run(
        engine.execute(
            "medicine.confirm",
            uid,
            {"medicine_id": med["id"], "confirmed_by_user": True},
        )
    )
    assert confirmed.success is True
    assert confirmed.data["status"] == "taken"

    # Task create & complete
    task_res = asyncio.run(engine.execute("task.create", uid, {"title": "Evening walk"}))
    assert task_res.success is True
    task_id = task_res.data["id"]

    done_res = asyncio.run(engine.execute("task.complete", uid, {"task_id": task_id}))
    assert done_res.data["status"] == "completed"

    # Family call & emergency SOS
    call_res = asyncio.run(engine.execute("family.call", uid))
    assert call_res.success is True

    sos_res = asyncio.run(
        engine.execute("emergency.sos", uid, {"reason": "Chest pain", "trigger_phrase": "chest pain"})
    )
    assert sos_res.success is True
    assert sos_res.data["emergency_number"] == "112"
    assert sos_res.data["is_simulated"] is True

