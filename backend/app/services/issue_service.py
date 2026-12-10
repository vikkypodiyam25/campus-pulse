"""Issue service: validation, access, and business rules."""

from datetime import datetime, timedelta
from typing import Optional
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.core.constants import IssueStatus, Priority, Role
from app.crud import issue as crud
from app.models.issue import Issue
from app.schemas.issue import (
    CategoryCreate, IssueCreate, IssueListResponse, IssueRead, IssueUpdate,
    PriorityUpdate, StatusHistoryRead, StatusUpdate,
)
from app.services import priority_service, workflow_service
from app.utils.response import total_pages
from app.utils.time_utils import days_since

SORT_OPTIONS = ("newest", "oldest", "priority")
MAX_PAGE_SIZE = 100


# BR-3: Maximum 5 issues per IST day
def check_daily_limit(db, user):
    ist = ZoneInfo("Asia/Kolkata")
    today = datetime.now(ist).date()
    start = datetime.combine(today, datetime.min.time(), tzinfo=ist)
    end = start + timedelta(days=1)

    count = db.query(func.count(Issue.id)).filter(
        Issue.creator_id == user.id,
        Issue.created_at >= start,
        Issue.created_at < end,
    ).scalar() or 0

    if count >= 5:
        raise HTTPException(429, "Daily limit: only 5 issues allowed")


def _is_org_admin(user):
    return user.role == Role.ORG_ADMIN


def _can_see(user, issue):
    if _is_org_admin(user):
        return True
    if issue.campus_id is None:
        return issue.creator_id == user.id
    return user.campus_id is not None and issue.campus_id == user.campus_id


def _can_manage(user, issue):
    return _is_org_admin(user) or (
        user.role == Role.CAMPUS_ADMIN and issue.campus_id == user.campus_id
    )


def get_visible_issue(db, issue_id, user):
    issue = crud.get_issue(db, issue_id)
    if issue is None or not _can_see(user, issue):
        raise HTTPException(404, "Issue not found")
    return issue


def serialize_issue(issue, viewer):
    out = IssueRead.model_validate(issue)
    out.category_name = issue.category.name if issue.category else None
    if issue.is_anonymous and issue.creator_id != viewer.id:
        out.creator_id = None
    return out


# Categories
def list_categories(db, user, include_inactive=False):
    return crud.list_categories(
        db, active_only=not (include_inactive and _is_org_admin(user))
    )


def create_category(db, data: CategoryCreate, user):
    if not _is_org_admin(user):
        raise HTTPException(403, "Only org admin can create categories")
    if crud.get_category_by_name(db, data.name):
        raise HTTPException(409, "Category already exists")

    try:
        cat = crud.create_category(db, data.name, data.description)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Category already exists")

    db.refresh(cat)
    return cat


# Issues
def create_issue(db, data: IssueCreate, user):
    category = crud.get_category(db, data.category_id)
    if not category or not category.is_active:
        raise HTTPException(400, "Invalid or inactive category")

    if user.role == Role.STUDENT:
        check_daily_limit(db, user)

    if user.campus_id is not None:
        duplicate = crud.find_active_duplicate(
            db, title=data.title, category_id=data.category_id,
            campus_id=user.campus_id
        )
        if duplicate:
            raise HTTPException(409, detail={
                "code": "duplicate_issue",
                "message": "Issue already reported. Support existing report.",
                "issue_id": duplicate.id,
            })

    priority = priority_service.calculate_priority(
        upvote_count=0, age_days=0, category_name=category.name
    )

    try:
        issue = crud.create_issue(
            db, title=data.title, description=data.description,
            category_id=category.id, campus_id=user.campus_id,
            creator_id=user.id, is_anonymous=data.is_anonymous,
            priority=priority,
        )
        workflow_service.record_initial_status(db, issue, user.id)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return serialize_issue(crud.get_issue(db, issue.id), user)


def list_issues(
    db, user, *, status_filter=None, priority=None, category_id=None,
    campus_id=None, search=None, sort="newest", page=1, page_size=20,
    mine=False,
):
    if status_filter and status_filter not in IssueStatus.ALL:
        raise HTTPException(400, f"Invalid status '{status_filter}'")
    if priority and priority not in Priority.ALL:
        raise HTTPException(400, f"Invalid priority '{priority}'")
    if sort not in SORT_OPTIONS:
        raise HTTPException(400, f"Invalid sort: {sort}")

    page = max(page, 1)
    page_size = min(max(page_size, 1), MAX_PAGE_SIZE)

    if _is_org_admin(user):
        scope_campus = campus_id
        creator_scope = user.id if mine else None
    else:
        scope_campus = user.campus_id
        creator_scope = user.id if mine or user.campus_id is None else None

    items, total = crud.list_issues(
        db, campus_id=scope_campus, creator_id=creator_scope,
        status=status_filter, priority=priority, category_id=category_id,
        search=(search or "").strip() or None, sort=sort,
        page=page, page_size=page_size,
    )

    return IssueListResponse(
        items=[serialize_issue(i, user) for i in items],
        total=total, page=page, page_size=page_size,
        total_pages=total_pages(total, page_size),
    )


def get_issue(db, issue_id, user):
    return serialize_issue(get_visible_issue(db, issue_id, user), user)


def update_issue(db, issue_id, data: IssueUpdate, user):
    issue = get_visible_issue(db, issue_id, user)

    if issue.creator_id != user.id:
        raise HTTPException(403, "Only creator can edit")
    if issue.status != IssueStatus.OPEN:
        raise HTTPException(409, "Only open issues can be edited")

    fields = data.model_dump(exclude_unset=True)
    if not fields:
        raise HTTPException(400, "Nothing to update")

    try:
        crud.update_issue_fields(db, issue, fields)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return serialize_issue(crud.get_issue(db, issue.id), user)


def delete_issue(db, issue_id, user):
    issue = get_visible_issue(db, issue_id, user)

    if issue.creator_id != user.id:
        raise HTTPException(403, "Only creator can delete")
    if issue.status != IssueStatus.OPEN:
        raise HTTPException(409, "Only open issues can be deleted")

    try:
        crud.delete_issue(db, issue)
        db.commit()
    except Exception:
        db.rollback()
        raise


def change_status(db, issue_id, data: StatusUpdate, user):
    issue = get_visible_issue(db, issue_id, user)
    if not _can_manage(user, issue):
        raise HTTPException(403, "Only campus/org admin can change status")

    workflow_service.apply_status_change(
        db, issue, data.new_status, user.id, data.note
    )
    return serialize_issue(crud.get_issue(db, issue.id), user)


def set_priority(db, issue_id, data: PriorityUpdate, user):
    issue = get_visible_issue(db, issue_id, user)
    if not _can_manage(user, issue):
        raise HTTPException(403, "Only campus/org admin can change priority")

    try:
        crud.update_issue_fields(db, issue, {"priority": data.priority})
        db.commit()
    except Exception:
        db.rollback()
        raise

    return serialize_issue(crud.get_issue(db, issue.id), user)


def recalculate_priority(db, issue_id, user):
    issue = get_visible_issue(db, issue_id, user)
    if not _can_manage(user, issue):
        raise HTTPException(403, "Only campus/org admin can recalculate priority")
    if issue.status in (IssueStatus.RESOLVED, IssueStatus.CLOSED):
        raise HTTPException(409, "Priority is frozen")

    priority = priority_service.calculate_priority(
        upvote_count=crud.count_upvotes(db, issue.id),
        age_days=days_since(issue.created_at),
        category_name=issue.category.name if issue.category else None,
    )

    try:
        crud.update_issue_fields(db, issue, {"priority": priority})
        db.commit()
    except Exception:
        db.rollback()
        raise

    return serialize_issue(crud.get_issue(db, issue.id), user)


def get_history(db, issue_id, user):
    issue = get_visible_issue(db, issue_id, user)
    history = []

    for h in crud.list_history(db, issue.id):
        item = StatusHistoryRead.model_validate(h)
        if issue.is_anonymous and h.old_status is None and issue.creator_id != user.id:
            item.changed_by_id = None
        history.append(item)

    return history
