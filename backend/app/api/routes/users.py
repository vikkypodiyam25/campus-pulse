
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.constants import Role
from app.db.database import get_db
from app.models.campus import Campus
from app.models.issue import Issue
from app.models.user import User
from app.schemas.user import CampusAssignment, UserResponse


router = APIRouter(
    prefix="/api/users",
    tags=["Users"]
)


@router.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    # Return the profile of the authenticated user
    return current_user


@router.post("/me/campus", response_model=UserResponse)
def assign_my_campus(
    data: CampusAssignment,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Let a student choose one existing active campus without changing their role."""
    if current_user.role != Role.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only student accounts can select a campus",
        )

    # Serialize concurrent requests so an existing campus link cannot be replaced.
    user = (
        db.query(User)
        .filter(User.id == current_user.id)
        .with_for_update()
        .first()
    )
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    if user.campus_id is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Your account is already linked to a campus",
        )

    campus = (
        db.query(Campus)
        .filter(Campus.id == data.campus_id, Campus.is_active.is_(True))
        .first()
    )
    if campus is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active campus not found",
        )

    user.campus_id = campus.id
    # Publishing is explicit: a student's private drafts join only the campus
    # they selected, in the same transaction as their one-time campus link.
    db.query(Issue).filter(
        Issue.creator_id == user.id,
        Issue.campus_id.is_(None),
    ).update({Issue.campus_id: campus.id}, synchronize_session=False)
    db.commit()
    db.refresh(user)
    return user
