"""Optional Twilio SMS provider when Twilio credentials are configured."""

from __future__ import annotations

import httpx

from app.notifications.base import NotificationProvider, NotificationResult
from app.notifications.mock_provider import SIMULATED_LABEL


class TwilioNotificationProvider(NotificationProvider):
    """Sends SMS via Twilio REST API only when valid credentials are present."""

    def __init__(self, account_sid: str, auth_token: str, from_phone: str) -> None:
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.from_phone = from_phone

    def send_alert(self, recipient_phone: str, recipient_name: str, message: str) -> NotificationResult:
        url = f"https://api.twilio.com/2010-04-01/Accounts/{self.account_sid}/Messages.json"
        try:
            response = httpx.post(
                url,
                data={
                    "From": self.from_phone,
                    "To": recipient_phone,
                    "Body": message,
                },
                auth=(self.account_sid, self.auth_token),
                timeout=10.0,
            )
            if 200 <= response.status_code < 300:
                return NotificationResult(
                    delivered=True,
                    is_simulated=False,
                    provider_name="twilio",
                    status_label="Confirmed sent via Twilio SMS.",
                    detail=f"Twilio SID accepted message for {recipient_name}.",
                )
            return NotificationResult(
                delivered=False,
                is_simulated=True,
                provider_name="twilio_failed",
                status_label=SIMULATED_LABEL,
                detail=f"Twilio rejected delivery (HTTP {response.status_code}); no real message was sent.",
            )
        except Exception as exc:
            return NotificationResult(
                delivered=False,
                is_simulated=True,
                provider_name="twilio_error",
                status_label=SIMULATED_LABEL,
                detail=f"Twilio unavailable ({exc}); no real message was sent.",
            )

