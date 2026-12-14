from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.api.dependencies import get_current_user
from app.crud.comment import (
    create_comment,
    delete_comment,
    get_comment_by_id,
    get_comments_by_issue,
    update_comment,
)
from app.services.issue_service import get_visible_issue, _can_manage
from app.core.constants import Role

from app.schemas.comment import (
    CommentCreate,
    CommentResponse,
    CommentUpdate,
)

router = APIRouter(
    prefix="/issues",
    tags=["Comments"]
)


def comment_payload(issue, comment):
    return {
        "id": comment.id,
        "issue_id": comment.issue_id,
        "user_id": None if issue.is_anonymous and comment.user_id == issue.creator_id else comment.user_id,
        "body": comment.body,
        "author_role": comment.author_role,
        "is_internal": comment.is_internal,
        "created_at": comment.created_at,
        "updated_at": comment.updated_at,
    }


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
    issue = get_visible_issue(db, issue_id, current_user)
    if comment_data.is_internal and not _can_manage(current_user, issue):
        raise HTTPException(status_code=403, detail="Only staff can create internal notes")
    if issue.status == "closed":
        raise HTTPException(status_code=409, detail="Comments cannot be added to a closed issue")
    comment = create_comment(
        db=db,
        issue_id=issue_id,
        user_id=current_user.id,
        body=comment_data.body,
        is_internal=comment_data.is_internal,
    )
    return comment_payload(issue, comment)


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
    issue = get_visible_issue(db, issue_id, current_user)
    comments = get_comments_by_issue(
        db=db,
        issue_id=issue_id,
        skip=skip,
        limit=limit,
        include_internal=_can_manage(current_user, issue),
    )

    return [comment_payload(issue, comment) for comment in comments]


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
    issue = get_visible_issue(db, issue_id, current_user)
    comment = get_comment_by_id(db, comment_id)
    if comment is None or comment.issue_id != issue_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    if comment.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only edit your own comments")

    if comment.is_internal and not _can_manage(current_user, issue):
        raise HTTPException(status_code=404, detail="Comment not found")
    comment = update_comment(db, comment, comment_data.body)
    return comment_payload(issue, comment)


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
    issue = get_visible_issue(db, issue_id, current_user)
    comment = get_comment_by_id(db, comment_id)
    if comment is None or comment.issue_id != issue_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")
    if comment.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only delete your own comments")
    if comment.is_internal and not _can_manage(current_user, issue):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")

    delete_comment(db, comment)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
