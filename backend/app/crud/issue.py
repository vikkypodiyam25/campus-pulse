"""Sirf DB queries. Business rules services mein hain. create/update yahan flush karte hain,
commit service karti hai (taaki status + history atomic rahe)."""
from datetime import datetime
from typing import List, Optional, Tuple

from sqlalchemy import case, or_, and_
from sqlalchemy.orm import Session, joinedload

from app.core.constants import IssueStatus
from app.models.category import Category
from app.core.constants import ISSUE_CATEGORIES
from app.models.issue import Issue
from app.models.status_history import StatusHistory
from app.services.priority_service import priority_score


# ---------- categories ----------
def get_category(db: Session, category_id: int) -> Optional[Category]:
    return db.query(Category).filter(Category.id == category_id).first()


def get_category_by_name(db: Session, name: str) -> Optional[Category]:
    return db.query(Category).filter(Category.name.ilike(name)).first()


def list_categories(db: Session, active_only: bool = True) -> List[Category]:
    q = db.query(Category)
    q = q.filter(Category.name.in_(ISSUE_CATEGORIES))
    if active_only:
        q = q.filter(Category.is_active.is_(True))
    return q.order_by(Category.name).all()


def create_category(db: Session, name: str, description: Optional[str]) -> Category:
    cat = Category(name=name, description=description)
    db.add(cat)
    db.flush()
    return cat


# ---------- issues ----------
def create_issue(db: Session, *, title: str, description: str, category_id: int,
                 campus_id: Optional[int], creator_id: int, is_anonymous: bool, priority: str,
                 is_private: bool = False) -> Issue:
    issue = Issue(
        title=title, description=description, category_id=category_id,
        campus_id=campus_id, creator_id=creator_id, is_anonymous=is_anonymous,
        status=IssueStatus.OPEN, priority=priority,
        is_private=is_private,
    )
    db.add(issue)
    db.flush()  # id mil jaati hai, commit service karegi
    return issue


def find_active_duplicate(db: Session, *, title: str, category_id: int, campus_id: int) -> Optional[Issue]:
    """Find an open/in-progress issue with the same title and category on a campus."""
    existing = (
        db.query(Issue)
        .filter(
            Issue.campus_id == campus_id,
            Issue.category_id == category_id,
            Issue.status.in_((IssueStatus.OPEN, IssueStatus.IN_PROGRESS)),
        )
        .order_by(Issue.id.asc())
        .all()
    )
    wanted = " ".join(title.split()).casefold()
    return next((issue for issue in existing if " ".join(issue.title.split()).casefold() == wanted), None)


def get_issue(db: Session, issue_id: int) -> Optional[Issue]:
    return (
        db.query(Issue).options(joinedload(Issue.category))
        .filter(Issue.id == issue_id).first()
    )


def list_issues(
    db: Session, *, campus_id: Optional[int] = None, creator_id: Optional[int] = None,
    status: Optional[str] = None, priority: Optional[str] = None,
    category_id: Optional[int] = None, search: Optional[str] = None,
    sort: str = "newest", page: int = 1, page_size: int = 20,
    include_orgwide: bool = False,
    include_hidden: bool = False,
) -> Tuple[List[Issue], int]:
    q = db.query(Issue).options(joinedload(Issue.category))
    if not include_hidden:
        q = q.filter(Issue.is_hidden.is_(False), Issue.is_removed.is_(False))
    if campus_id is not None:
        campus_scope = Issue.campus_id == campus_id
        if include_orgwide:
            campus_scope = or_(campus_scope, and_(Issue.campus_id.is_(None), Issue.is_private.is_(False)))
        q = q.filter(campus_scope)
    elif include_orgwide:
        q = q.filter(Issue.campus_id.is_(None), Issue.is_private.is_(False))
    if creator_id is not None:
        q = q.filter(Issue.creator_id == creator_id)
    if status:
        q = q.filter(Issue.status == status)
    if priority:
        q = q.filter(Issue.priority == priority)
    if category_id is not None:
        q = q.filter(Issue.category_id == category_id)
    if search:
        like = f"%{search}%"
        q = q.filter(or_(Issue.title.ilike(like), Issue.description.ilike(like)))

    total = q.count()

    if sort == "oldest":
        q = q.order_by(Issue.created_at.asc(), Issue.id.asc())
    elif sort == "priority":
        ranked = q.all()
        active_statuses = (IssueStatus.OPEN, IssueStatus.ACKNOWLEDGED, IssueStatus.IN_PROGRESS)
        ranked.sort(key=lambda issue: (
            0 if issue.status in active_statuses else 1,
            -priority_score(db, issue) if issue.status in active_statuses else 0,
            issue.created_at,
            issue.id,
        ))
        return ranked[(page - 1) * page_size:page * page_size], total
    else:  # newest
        q = q.order_by(Issue.created_at.desc(), Issue.id.desc())

    items = q.offset((page - 1) * page_size).limit(page_size).all()
    return items, total


def update_issue_fields(db: Session, issue: Issue, fields: dict) -> Issue:
    for key, value in fields.items():
        setattr(issue, key, value)
    db.flush()
    return issue


def delete_issue(db: Session, issue: Issue) -> None:
    db.delete(issue)
    db.flush()


def list_history(db: Session, issue_id: int) -> List[StatusHistory]:
    return (
        db.query(StatusHistory).filter(StatusHistory.issue_id == issue_id)
        .order_by(StatusHistory.id.asc()).all()
    )


def list_resolved_before(db: Session, cutoff: datetime) -> List[Issue]:
    return (
        db.query(Issue)
        .filter(Issue.status == IssueStatus.RESOLVED, Issue.resolved_at <= cutoff)
        .order_by(Issue.id).all()
    )


def count_upvotes(db: Session, issue_id: int) -> int:
    """Member 3 ka Upvote model (issue_id column) use karta hai. Model abhi na ho to 0."""
    try:
        from app.models.upvote import Upvote
    except ImportError:
        return 0
    return db.query(Upvote).filter(Upvote.issue_id == issue_id).count()
