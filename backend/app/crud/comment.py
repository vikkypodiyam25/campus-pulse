from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.comment import Comment


def create_comment(
    db: Session,
    issue_id: int,
    user_id: int,
    body: str
):
    new_comment = Comment(
        issue_id=issue_id,
        user_id=user_id,
        body=body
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
    limit: int = 20
):
    statement = (
        select(Comment)
        .where(Comment.issue_id == issue_id)
        .order_by(Comment.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def count_comments_by_issue(
    db: Session,
    issue_id: int
) -> int:
    statement = (
        select(func.count())
        .select_from(Comment)
        .where(Comment.issue_id == issue_id)
    )

    return db.scalar(statement) or 0
