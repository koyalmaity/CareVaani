"""Family access permission and elder consent enforcement helpers."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.access_permission import AccessPermission
from app.models.family_member import FamilyMember
from app.models.user import User


def get_authorized_family_link(
    db: Session,
    family_user: User,
    elder_user_id: int,
) -> tuple[FamilyMember, AccessPermission]:
    """Verify an active family link and elder consent exist before sharing any data."""
    link = (
        db.query(FamilyMember)
        .filter(
            FamilyMember.elder_user_id == elder_user_id,
            FamilyMember.family_user_id == family_user.id,
            FamilyMember.status == "active",
        )
        .first()
    )
    if not link:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have an active family link for this elder account.",
        )

    permission = (
        db.query(AccessPermission)
        .filter(
            AccessPermission.elder_user_id == elder_user_id,
            AccessPermission.family_member_id == link.id,
        )
        .first()
    )
    if not permission or not permission.consent_given:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: the elder user has not granted consent.",
        )
    return link, permission

