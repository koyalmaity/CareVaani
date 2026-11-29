"""Abstract notification provider interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class NotificationResult:
    """Explicit result returned by notification providers."""

    delivered: bool
    is_simulated: bool
    provider_name: str
    status_label: str
    detail: Optional[str] = None


class NotificationProvider(ABC):
    """Base interface for alert/reminder delivery providers."""

    @abstractmethod
    def send_alert(self, recipient_phone: str, recipient_name: str, message: str) -> NotificationResult:
        """Send an emergency or reminder alert and return honest delivery status."""

