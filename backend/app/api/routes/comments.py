from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.api.dependencies import get_current_user
from app.crud.comment import (
    create_comment,
    delete_comment,
    get_comment_by_id,
    get_comments_by_issue,
    count_comments_by_issue,
    update_comment,
)
from app.services.issue_service import get_visible_issue

from app.schemas.comment import (
    CommentCreate,
    CommentResponse,
    CommentUpdate,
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
    get_visible_issue(db, issue_id, current_user)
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
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    get_visible_issue(db, issue_id, current_user)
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
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    get_visible_issue(db, issue_id, current_user)
    total = count_comments_by_issue(
        db=db,
        issue_id=issue_id
    )

    return {
        "issue_id": issue_id,
        "total_comments": total
    }


@router.patch(
    "/{issue_id}/comments/{comment_id}",
    response_model=CommentResponse,
)
def edit_comment(
    issue_id: int,
    comment_id: int,
    comment_data: CommentUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    get_visible_issue(db, issue_id, current_user)
    comment = get_comment_by_id(db, comment_id)
    if comment is None or comment.issue_id != issue_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    if comment.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only edit your own comments")

    return update_comment(db, comment, comment_data.body)


@router.delete(
    "/{issue_id}/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_comment(
    issue_id: int,
    comment_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    get_visible_issue(db, issue_id, current_user)
    comment = get_comment_by_id(db, comment_id)
    if comment is None or comment.issue_id != issue_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    if comment.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only delete your own comments")

    delete_comment(db, comment)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
