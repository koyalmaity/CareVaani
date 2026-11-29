"""Factory returning the configured notification provider."""

from __future__ import annotations

from app.config import get_settings
from app.notifications.base import NotificationProvider
from app.notifications.mock_provider import MockNotificationProvider
from app.notifications.twilio_provider import TwilioNotificationProvider


def get_notification_provider() -> NotificationProvider:
    """Use Twilio only if all credentials are set; otherwise use MockNotificationProvider."""
    settings = get_settings()
    if (
        settings.twilio_account_sid.strip()
        and settings.twilio_auth_token.strip()
        and settings.twilio_phone_number.strip()
    ):
        return TwilioNotificationProvider(
            account_sid=settings.twilio_account_sid.strip(),
            auth_token=settings.twilio_auth_token.strip(),
            from_phone=settings.twilio_phone_number.strip(),
        )
    return MockNotificationProvider()

