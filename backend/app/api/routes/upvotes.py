from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.crud.upvote import (
    create_upvote,
    delete_upvote,
    has_upvoted,
    count_upvotes,
)

from app.db.database import get_db
from app.api.dependencies import get_current_user
from app.services.issue_service import get_visible_issue


router = APIRouter(
    prefix="/issues",
    tags=["Upvotes"]
)


@router.post("/{issue_id}/upvote")
def add_upvote(
    issue_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    get_visible_issue(db, issue_id, current_user)
    upvote = create_upvote(
        db=db,
        user_id=current_user.id,
        issue_id=issue_id
    )

    if upvote is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already upvoted this issue."
        )

    return {
        "message": "Issue upvoted successfully",
        "issue_id": issue_id
    }


@router.delete("/{issue_id}/upvote")
def remove_upvote(
    issue_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    get_visible_issue(db, issue_id, current_user)
    deleted = delete_upvote(
        db=db,
        user_id=current_user.id,
        issue_id=issue_id
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="You have not upvoted this issue."
        )

    return {
        "message": "Upvote removed successfully",
        "issue_id": issue_id
    }


@router.get("/{issue_id}/upvote")
def get_upvote_status(
    issue_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    get_visible_issue(db, issue_id, current_user)
    return {
        "issue_id": issue_id,
        "has_upvoted": has_upvoted(
            db=db,
            user_id=current_user.id,
            issue_id=issue_id
        ),
        "total_upvotes": count_upvotes(
            db=db,
            issue_id=issue_id
        )
    }
