"""Exports all SQLAlchemy models so Alembic and metadata.create_all discover them."""

from app.models.access_permission import AccessPermission
from app.models.alert import Alert
from app.models.appointment import Appointment
from app.models.audit_log import AuditLog
from app.models.conversation import Conversation, Message
from app.models.dose_log import DoseLog
from app.models.emergency_contact import EmergencyContact
from app.models.family_member import FamilyMember
from app.models.health_profile import HealthProfile
from app.models.medicine import Medicine
from app.models.medicine_schedule import MedicineSchedule
from app.models.profile import Profile
from app.models.task import Task
from app.models.user import User

__all__ = [
    "User",
    "Profile",
    "HealthProfile",
    "EmergencyContact",
    "Medicine",
    "MedicineSchedule",
    "DoseLog",
    "Task",
    "Appointment",
    "Conversation",
    "Message",
    "Alert",
    "FamilyMember",
    "AccessPermission",
    "AuditLog",
]

