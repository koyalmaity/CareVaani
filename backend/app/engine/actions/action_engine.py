"""Unified ActionEngine dispatching validated CareVaani domain actions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Union

from app.engine.actions import emergency_actions, medicine_actions, task_actions


@dataclass
class ActionResult:
    """Result returned after executing an engine action."""

    success: bool
    action: str
    message: str
    data: Dict[str, Any] = field(default_factory=dict)


class ActionEngine:
    """Executes medicine, task, appointment, and emergency actions safely."""

    async def execute(
        self,
        action_name: str,
        user_id: Union[str, int],
        params: Optional[Dict[str, Any]] = None,
    ) -> ActionResult:
        p = params or {}

        if action_name in ("emergency.sos", "emergency.call_contact"):
            data = await emergency_actions.call_emergency_contact(
                user_id,
                reason=p.get("reason", "Emergency assistance requested"),
                trigger_phrase=p.get("trigger_phrase"),
            )
            return ActionResult(
                success=bool(data.get("ok")),
                action=action_name,
                message=data.get("notification_label", "Emergency action processed."),
                data=data,
            )

        if action_name == "family.call":
            data = await emergency_actions.notify_family_call_request(user_id)
            return ActionResult(
                success=bool(data.get("ok")),
                action=action_name,
                message="Family call request logged.",
                data=data,
            )

        if action_name == "medicine.list":
            meds = medicine_actions.get_user_medicines(user_id)
            return ActionResult(True, action_name, f"Found {len(meds)} medicine(s).", {"medicines": meds})

        if action_name == "medicine.upcoming":
            meds = medicine_actions.get_upcoming_medicines(user_id)
            return ActionResult(True, action_name, f"Found {len(meds)} upcoming reminder(s).", {"reminders": meds})

        if action_name == "medicine.confirm":
            data = medicine_actions.confirm_medicine_dose(
                user_id,
                medicine_id=int(p["medicine_id"]),
                confirmed_by_user=bool(p.get("confirmed_by_user", False)),
                schedule_id=p.get("schedule_id"),
                notes=p.get("notes"),
            )
            return ActionResult(True, action_name, "Dose confirmed.", data)

        if action_name == "medicine.snooze":
            data = medicine_actions.snooze_medicine_dose(
                user_id,
                medicine_id=int(p["medicine_id"]),
                delay_minutes=int(p.get("delay_minutes", 15)),
                schedule_id=p.get("schedule_id"),
            )
            return ActionResult(True, action_name, "Reminder snoozed.", data)

        if action_name == "task.list":
            tasks = task_actions.get_pending_tasks(user_id)
            return ActionResult(True, action_name, f"Found {len(tasks)} pending task(s).", {"tasks": tasks})

        if action_name == "task.create":
            data = task_actions.create_task_record(
                user_id,
                title=p["title"],
                description=p.get("description"),
                category=p.get("category", "general"),
                due_at=p.get("due_at"),
            )
            return ActionResult(True, action_name, "Task created.", data)

        if action_name == "task.complete":
            data = task_actions.complete_task_record(user_id, task_id=int(p["task_id"]))
            return ActionResult(True, action_name, "Task completed.", data)

        if action_name == "appointment.list":
            appts = task_actions.get_upcoming_appointments(user_id)
            return ActionResult(
                True,
                action_name,
                f"Found {len(appts)} upcoming appointment(s).",
                {"appointments": appts},
            )

        return ActionResult(
            success=False,
            action=action_name,
            message=f"Unsupported action '{action_name}'.",
        )

