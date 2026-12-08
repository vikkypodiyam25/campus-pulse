from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.crud.upvote import count_upvotes, create_upvote, delete_upvote, has_upvoted
from app.db.database import get_db
from app.models.user import User


router = APIRouter(prefix="/api/issues", tags=["Upvotes"])


def ensure_issue_exists(db: Session, issue_id: int) -> None:
    try:
        exists = db.scalar(
            text("SELECT 1 FROM issues WHERE id = :issue_id"),
            {"issue_id": issue_id},
        )
    except SQLAlchemyError:
        exists = None
    if exists is None:
        raise HTTPException(status_code=404, detail="Issue not found")


@router.post("/{issue_id}/upvote", status_code=status.HTTP_201_CREATED)
def add_upvote(
    issue_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_issue_exists(db, issue_id)
    upvote = create_upvote(db, current_user.id, issue_id)
    if upvote is None:
        raise HTTPException(status_code=409, detail="You have already upvoted this issue.")
    return {"message": "Issue upvoted successfully", "issue_id": issue_id}


@router.delete("/{issue_id}/upvote")
def remove_upvote(
    issue_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_issue_exists(db, issue_id)
    deleted = delete_upvote(db, current_user.id, issue_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="You have not upvoted this issue.")
    return {"message": "Upvote removed successfully", "issue_id": issue_id}


@router.get("/{issue_id}/upvote")
def get_upvote_status(
    issue_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_issue_exists(db, issue_id)
    return {
        "issue_id": issue_id,
        "has_upvoted": has_upvoted(db, current_user.id, issue_id),
        "total_upvotes": count_upvotes(db, issue_id),
    }


@router.get("/{issue_id}/upvote/count")
def get_upvote_count(
    issue_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_issue_exists(db, issue_id)
    return {"issue_id": issue_id, "total_upvotes": count_upvotes(db, issue_id)}
