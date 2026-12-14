from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.comment import Comment


def create_comment(
    db: Session,
    issue_id: int,
    user_id: int,
    body: str,
    is_internal: bool = False,
):
    new_comment = Comment(
        issue_id=issue_id,
        user_id=user_id,
        body=body,
        is_internal=is_internal,
    )

    db.add(new_comment)
    db.commit()
    db.refresh(new_comment)

    return new_comment


def get_comment_by_id(
    db: Session,
    comment_id: int
):
    statement = select(Comment).where(
        Comment.id == comment_id
    )

    return db.scalar(statement)


def update_comment(db: Session, comment: Comment, body: str) -> Comment:
    comment.body = body
    db.commit()
    db.refresh(comment)
    return comment


def delete_comment(db: Session, comment: Comment) -> None:
    db.delete(comment)
    db.commit()


def get_comments_by_issue(
    db: Session,
    issue_id: int,
    skip: int = 0,
    limit: int = 20,
    include_internal: bool = False,
):
    statement = (
        select(Comment)
        .where(Comment.issue_id == issue_id, Comment.is_removed.is_(False))
        .order_by(Comment.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    if not include_internal:
        statement = statement.where(Comment.is_internal.is_(False), Comment.is_hidden.is_(False))

    return list(db.scalars(statement).all())
