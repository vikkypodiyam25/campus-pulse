from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.crud.comment import (
    count_comments_by_issue,
    create_comment,
    delete_comment,
    get_comment_by_id,
    get_comments_by_issue,
    update_comment,
)
from app.db.database import get_db
from app.schemas.comment import CommentCreate, CommentResponse, CommentUpdate
from app.services.issue_service import get_visible_issue


router = APIRouter(prefix="/api/issues", tags=["Comments"])


@router.post(
    "/{issue_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_comment(
    issue_id: int,
    comment_data: CommentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    get_visible_issue(db, issue_id, current_user)
    return create_comment(db, issue_id, current_user.id, comment_data.body)


@router.get("/{issue_id}/comments", response_model=list[CommentResponse])
def list_comments(
    issue_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    get_visible_issue(db, issue_id, current_user)
    return get_comments_by_issue(db, issue_id, skip, limit)


@router.get("/{issue_id}/comments/count")
def get_comment_count(
    issue_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    get_visible_issue(db, issue_id, current_user)
    return {
        "issue_id": issue_id,
        "total_comments": count_comments_by_issue(db, issue_id),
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
        raise HTTPException(status_code=404, detail="Comment not found")
    if comment.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only edit your own comments")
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
        raise HTTPException(status_code=404, detail="Comment not found")
    if comment.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only delete your own comments")
    delete_comment(db, comment)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
