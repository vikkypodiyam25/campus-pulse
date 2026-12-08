from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.crud.comment import count_comments_by_issue, create_comment, get_comments_by_issue
from app.db.database import get_db
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentResponse


router = APIRouter(prefix="/api/issues", tags=["Comments"])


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


@router.post("/{issue_id}/comments", response_model=CommentResponse, status_code=201)
def add_comment(
    issue_id: int,
    comment_data: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_issue_exists(db, issue_id)
    return create_comment(db, issue_id, current_user.id, comment_data.body)


@router.get("/{issue_id}/comments", response_model=list[CommentResponse])
def list_comments(
    issue_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    ensure_issue_exists(db, issue_id)
    return get_comments_by_issue(db, issue_id, skip, limit)


@router.get("/{issue_id}/comments/count")
def get_comment_count(issue_id: int, db: Session = Depends(get_db)):
    ensure_issue_exists(db, issue_id)
    return {"issue_id": issue_id, "total_comments": count_comments_by_issue(db, issue_id)}
