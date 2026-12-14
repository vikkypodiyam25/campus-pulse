
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.api.dependencies import get_current_user
from app.core.constants import Role
from app.db.database import get_db
from app.models.campus import Campus
from app.models.issue import Issue
from app.models.user import User
from app.schemas.user import CampusAssignment, UserResponse, UserUpdate


router = APIRouter(
    prefix="/api/users",
    tags=["Users"]
)


@router.get("/", response_model=list[UserResponse])
def list_campus_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return only the user directory allowed by the administrator's role."""
    if current_user.role == Role.ORG_ADMIN:
        return db.query(User).order_by(User.name.asc(), User.id.asc()).all()

    if current_user.role == Role.CAMPUS_ADMIN and current_user.campus_id is not None:
        return (
            db.query(User)
            .filter(User.campus_id == current_user.campus_id)
            .order_by(User.name.asc(), User.id.asc())
            .all()
        )

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Only campus and organization admins can view campus users",
    )


def _admin_can_manage(current_user: User, target: User) -> bool:
    if current_user.role == Role.ORG_ADMIN:
        return True
    return (
        current_user.role == Role.CAMPUS_ADMIN
        and current_user.campus_id is not None
        and target.campus_id == current_user.campus_id
        and target.role == Role.STUDENT
    )


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in (Role.ORG_ADMIN, Role.CAMPUS_ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins can update accounts")

    target = db.query(User).filter(User.id == user_id).first()
    if target is None or not _admin_can_manage(current_user, target):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    if target.id == current_user.id and data.is_active is False:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot disable your own account")

    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nothing to update")
    for field in ("name", "email", "role", "is_active"):
        if field in changes and changes[field] is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"{field} cannot be empty")
    if "email" in changes and changes["email"] is not None:
        changes["email"] = changes["email"].strip().lower()
        exists = db.query(User).filter(func.lower(User.email) == changes["email"], User.id != target.id).first()
        if exists:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already in use")
    if "role" in changes and changes["role"] is not None:
        if current_user.role != Role.ORG_ADMIN:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only org admins can change account roles")
        if target.id == current_user.id and changes["role"] != Role.ORG_ADMIN:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot remove your own admin access")
    if "campus_id" in changes and changes["campus_id"] is not None:
        campus = db.query(Campus).filter(Campus.id == changes["campus_id"], Campus.is_active.is_(True)).first()
        if campus is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active campus not found")

    for key, value in changes.items():
        setattr(target, key, value)
    try:
        db.commit()
        db.refresh(target)
    except Exception:
        db.rollback()
        raise
    return target


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in (Role.ORG_ADMIN, Role.CAMPUS_ADMIN):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins can remove accounts")
    target = db.query(User).filter(User.id == user_id).first()
    if target is None or not _admin_can_manage(current_user, target):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    if target.id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot remove your own account")

    # Keep reports and history in the database; disabling is the safe remove action.
    target.is_active = False
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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
