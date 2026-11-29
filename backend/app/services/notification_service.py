"""Notification orchestration service using configured provider."""

from __future__ import annotations

from typing import Iterable, List, Tuple

from app.models.emergency_contact import EmergencyContact
from app.notifications.base import NotificationResult
from app.notifications.mock_provider import SIMULATED_LABEL
from app.notifications.provider_factory import get_notification_provider


def notify_emergency_contacts(
    contacts: Iterable[EmergencyContact],
    elder_name: str,
    message: str,
) -> Tuple[List[str], bool, str]:
    """Send SOS alert to registered emergency contacts and report honest status."""
    provider = get_notification_provider()
    contact_list = list(contacts)
    if not contact_list:
        return (
            ["No emergency contacts registered"],
            True,
            SIMULATED_LABEL,
        )

    summaries: List[str] = []
    any_real_delivery = False
    for contact in contact_list:
        result: NotificationResult = provider.send_alert(
            recipient_phone=contact.phone,
            recipient_name=contact.name,
            message=f"CareVaani SOS for {elder_name}: {message}",
        )
        if result.delivered and not result.is_simulated:
            any_real_delivery = True
        summaries.append(f"{contact.name} ({contact.phone}): {result.status_label}")

    is_simulated = not any_real_delivery
    label = "Sent via Twilio SMS." if any_real_delivery else SIMULATED_LABEL
    return summaries, is_simulated, label

