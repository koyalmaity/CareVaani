"""Family care circle, consent permissions, and permission-filtered dashboard router."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.family import (
    AccessPermissionOut,
    AccessPermissionUpdate,
    FamilyDashboardOut,
    FamilyInviteCreate,
    FamilyJoinRequest,
    FamilyMemberOut,
)
from app.security.authentication import get_current_user
from app.services import family_service

router = APIRouter(prefix="/api/family", tags=["Family Dashboard"])


@router.get("/members", response_model=List[FamilyMemberOut])
def list_my_family_members(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return family_service.list_family_members_for_elder(db, current_user.id)


@router.post("/invite", response_model=FamilyMemberOut, status_code=status.HTTP_201_CREATED)
def invite_family_member(
    payload: FamilyInviteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return family_service.invite_family_member(db, current_user, payload)


@router.post("/join", response_model=FamilyMemberOut)
def join_elder_circle(
    payload: FamilyJoinRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return family_service.join_by_invite_code(db, current_user, payload.invite_code)


@router.get("/connected-elders")
def list_connected_elders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return family_service.list_connected_elders_for_family(db, current_user.id)


@router.put("/permissions/{family_member_id}", response_model=AccessPermissionOut)
def update_permissions(
    family_member_id: int,
    payload: AccessPermissionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return family_service.update_family_permissions(
        db, current_user, family_member_id, payload
    )


@router.delete("/members/{family_member_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_member(
    family_member_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    family_service.revoke_family_member(db, current_user, family_member_id)
    return None


@router.get("/dashboard/{elder_user_id}", response_model=FamilyDashboardOut)
def view_family_dashboard(
    elder_user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return family_service.get_family_dashboard_for_elder(db, current_user, elder_user_id)

