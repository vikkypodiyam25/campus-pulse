from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.api.dependencies import get_current_user
from app.crud.comment import (
    create_comment,
    get_comments_by_issue,
    count_comments_by_issue,
)

from app.schemas.comment import (
    CommentCreate,
    CommentResponse,
)

router = APIRouter(
    prefix="/issues",
    tags=["Comments"]
)


# Create a comment on an issue
@router.post(
    "/{issue_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED
)
def add_comment(
    issue_id: int,
    comment_data: CommentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    comment = create_comment(
        db=db,
        issue_id=issue_id,
        user_id=current_user.id,
        body=comment_data.body
    )

    return comment


# Get comments of an issue
@router.get(
    "/{issue_id}/comments",
    response_model=list[CommentResponse]
)
def list_comments(
    issue_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    comments = get_comments_by_issue(
        db=db,
        issue_id=issue_id,
        skip=skip,
        limit=limit
    )

    return comments


# Get total comment count for an issue
@router.get("/{issue_id}/comments/count")
def get_comment_count(
    issue_id: int,
    db: Session = Depends(get_db)
):
    total = count_comments_by_issue(
        db=db,
        issue_id=issue_id
    )

    return {
        "issue_id": issue_id,
        "total_comments": total
    }