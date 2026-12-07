from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.upvote import Upvote


def get_upvote(
    db: Session,
    user_id: int,
    issue_id: int
):
    statement = select(Upvote).where(
        Upvote.user_id == user_id,
        Upvote.issue_id == issue_id
    )

    return db.scalar(statement)


def create_upvote(
    db: Session,
    user_id: int,
    issue_id: int
):
    existing_upvote = get_upvote(
        db,
        user_id,
        issue_id
    )

    if existing_upvote:
        return None

    new_upvote = Upvote(
        user_id=user_id,
        issue_id=issue_id
    )

    try:
        db.add(new_upvote)
        db.commit()
        db.refresh(new_upvote)

        return new_upvote

    except IntegrityError:
        db.rollback()
        return None


def delete_upvote(
    db: Session,
    user_id: int,
    issue_id: int
):
    existing_upvote = get_upvote(
        db,
        user_id,
        issue_id
    )

    if not existing_upvote:
        return False

    db.delete(existing_upvote)
    db.commit()

    return True


def has_upvoted(
    db: Session,
    user_id: int,
    issue_id: int
) -> bool:
    return get_upvote(
        db,
        user_id,
        issue_id
    ) is not None


def count_upvotes(
    db: Session,
    issue_id: int
) -> int:
    statement = select(func.count()).select_from(
        Upvote
    ).where(
        Upvote.issue_id == issue_id
    )

    return db.scalar(statement) or 0