"""Mock notification provider used when no external messaging provider is configured."""

from __future__ import annotations

import logging

from app.notifications.base import NotificationProvider, NotificationResult

logger = logging.getLogger(__name__)

SIMULATED_LABEL = "SIMULATED ALERT — No real message was sent."


class MockNotificationProvider(NotificationProvider):
    """Logs simulated alerts locally and clearly labels them as simulated."""

    def send_alert(self, recipient_phone: str, recipient_name: str, message: str) -> NotificationResult:
        logger.info(
            "%s To=%s (%s): %s",
            SIMULATED_LABEL,
            recipient_name,
            recipient_phone,
            message,
        )
        return NotificationResult(
            delivered=False,
            is_simulated=True,
            provider_name="mock",
            status_label=SIMULATED_LABEL,
            detail=f"Simulated alert recorded for {recipient_name} ({recipient_phone}).",
        )

