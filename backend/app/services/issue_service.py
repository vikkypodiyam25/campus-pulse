"""Issue service: validation, access, and business rules."""

from datetime import datetime, timedelta
from typing import Optional
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.core.constants import IssueStatus, Priority, Role, ISSUE_CATEGORIES
from app.crud import issue as crud
from app.models.issue import Issue
from app.schemas.issue import (
    CategoryCreate, IssueCreate, IssueListResponse, IssueRead, IssueUpdate,
    PriorityUpdate, StatusHistoryRead, StatusUpdate,
)
from app.services import priority_service, workflow_service
from app.utils.response import total_pages
from app.utils.time_utils import ensure_utc, utcnow

SORT_OPTIONS = ("newest", "oldest", "priority")
MAX_PAGE_SIZE = 100


def check_daily_limit(db, user):
    ist = ZoneInfo("Asia/Kolkata")
    today = datetime.now(ist).date()
    start = datetime.combine(today, datetime.min.time(), tzinfo=ist).astimezone(ZoneInfo("UTC"))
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
    if issue.is_hidden or issue.is_removed:
        return False
    if user.role == Role.CAMPUS_ADMIN:
        return issue.campus_id is not None and user.campus_id == issue.campus_id
    if issue.campus_id is None:
        return not issue.is_private
    return user.campus_id is not None and issue.campus_id == user.campus_id


def _can_manage(user, issue):
    return _is_org_admin(user) or (
        user.role == Role.CAMPUS_ADMIN and user.campus_id is not None
        and issue.campus_id is not None and issue.campus_id == user.campus_id
    )


def get_visible_issue(db, issue_id, user):
    issue = crud.get_issue(db, issue_id)
    if issue is None or not _can_see(user, issue):
        raise HTTPException(404, "Issue not found")
    return issue


def serialize_issue(issue, viewer, db=None):
    out = IssueRead.model_validate(issue)
    out.category_name = issue.category.name if issue.category else None
    out.is_reporter = issue.creator_id == viewer.id
    resolved_at = ensure_utc(issue.resolved_at) if issue.resolved_at else None
    out.can_reopen = bool(
        out.is_reporter and issue.status == IssueStatus.RESOLVED and resolved_at is not None
        and utcnow() - resolved_at <= timedelta(days=7)
    )
    if issue.is_anonymous:
        out.creator_id = None
    if db is not None:
        state = priority_service.overdue_state(db, issue)
        out.first_response_at = state["first_response_at"]
        out.is_overdue = state["is_overdue"]
        out.first_response_overdue = state["first_response_overdue"]
        out.resolve_overdue = state["resolve_overdue"]
        out.is_escalated = state["is_escalated"]
        out.escalation_reason = state["escalation_reason"]
        if issue.status in (IssueStatus.OPEN, IssueStatus.ACKNOWLEDGED, IssueStatus.IN_PROGRESS):
            out.priority_score = priority_service.priority_score(db, issue)
    return out


# Categories
def list_categories(db, user, include_inactive=False):
    return crud.list_categories(
        db, active_only=not (include_inactive and _is_org_admin(user))
    )


def create_category(db, data: CategoryCreate, user):
    if not _is_org_admin(user):
        raise HTTPException(403, "Only org admin can create categories")
    if data.name not in ISSUE_CATEGORIES:
        raise HTTPException(422, "Category is outside the seven supported categories")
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
        raise HTTPException(422, "Invalid or inactive category")

    if category.name not in ISSUE_CATEGORIES:
        raise HTTPException(422, "Category must be one of the seven supported categories")

    campus_was_supplied = "campus_id" in data.model_fields_set
    if user.role == Role.STUDENT and campus_was_supplied and data.campus_id is None:
        raise HTTPException(403, "Only the org admin can create an organization-wide issue")
    if user.role == Role.STUDENT and user.campus_id is None:
        raise HTTPException(403, "Join a campus before submitting an issue")
    elif user.role == Role.ORG_ADMIN:
        campus_id = data.campus_id
    else:
        if campus_was_supplied and data.campus_id != user.campus_id:
            raise HTTPException(403, "Members can only report to their own campus")
        campus_id = user.campus_id

    if user.role == Role.CAMPUS_ADMIN and user.campus_id is None:
        raise HTTPException(403, "Campus admin must be assigned to a campus")

    if user.role == Role.STUDENT:
        check_daily_limit(db, user)

    if campus_id is not None:
        duplicate = crud.find_active_duplicate(
            db, title=data.title, category_id=data.category_id,
            campus_id=campus_id
        )
        if duplicate:
            raise HTTPException(409, detail={
                "code": "duplicate_issue",
                "message": "Issue already reported. Support existing report.",
                "issue_id": duplicate.id,
            })

    priority = priority_service.calculate_priority(category_name=category.name)

    try:
        issue = crud.create_issue(
            db, title=data.title, description=data.description,
            category_id=category.id, campus_id=campus_id,
            creator_id=user.id, is_anonymous=data.is_anonymous,
            priority=priority, is_private=False,
        )
        workflow_service.record_initial_status(db, issue, user.id)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return serialize_issue(crud.get_issue(db, issue.id), user, db)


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
        creator_scope = user.id if mine else None
        if user.role == Role.CAMPUS_ADMIN and scope_campus is None:
            return IssueListResponse(items=[], total=0, page=page, page_size=page_size, total_pages=0)
        if user.role == Role.STUDENT and scope_campus is None and mine:
            return IssueListResponse(items=[], total=0, page=page, page_size=page_size, total_pages=0)

    items, total = crud.list_issues(
        db, campus_id=scope_campus, creator_id=creator_scope,
        status=status_filter, priority=priority, category_id=category_id,
        search=(search or "").strip() or None, sort=sort,
        page=page, page_size=page_size,
        include_orgwide=(user.role == Role.STUDENT and not mine),
        include_hidden=_is_org_admin(user),
    )

    return IssueListResponse(
        items=[serialize_issue(i, user, db) for i in items],
        total=total, page=page, page_size=page_size,
        total_pages=total_pages(total, page_size),
    )


def get_issue(db, issue_id, user):
    return serialize_issue(get_visible_issue(db, issue_id, user), user, db)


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

    return serialize_issue(crud.get_issue(db, issue.id), user, db)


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
    if issue.status in (IssueStatus.CLOSED, IssueStatus.MERGED):
        raise HTTPException(409, f"Issues in '{issue.status}' status cannot be changed")
    is_reopen = issue.status == IssueStatus.RESOLVED and data.new_status == IssueStatus.OPEN
    owner_reopen = is_reopen and issue.creator_id == user.id
    if not owner_reopen and not _can_manage(user, issue):
        raise HTTPException(403, "Only campus/org admin can change status")

    workflow_service.apply_status_change(
        db, issue, data.new_status, user.id, data.note,
        allow_owner_reopen=owner_reopen,
    )
    return serialize_issue(crud.get_issue(db, issue.id), user, db)


def merge_issue(db, duplicate_id, target_id, user):
    duplicate = get_visible_issue(db, duplicate_id, user)
    target = get_visible_issue(db, target_id, user)
    if not _can_manage(user, duplicate) or not _can_manage(user, target):
        raise HTTPException(403, "Only the campus admin for these issues or org admin can merge")
    if duplicate.id == target.id:
        raise HTTPException(409, "An issue cannot be merged into itself")
    if duplicate.campus_id != target.campus_id:
        raise HTTPException(409, "Issues must belong to the same campus")
    if duplicate.status in (IssueStatus.CLOSED, IssueStatus.MERGED) or target.status in (IssueStatus.CLOSED, IssueStatus.MERGED):
        raise HTTPException(409, "Closed or merged issues cannot be merged")
    from app.models.upvote import Upvote
    try:
        for vote in db.query(Upvote).filter(Upvote.issue_id == duplicate.id).all():
            existing = db.query(Upvote).filter(Upvote.issue_id == target.id, Upvote.user_id == vote.user_id).first()
            if existing:
                db.delete(vote)
            else:
                vote.issue_id = target.id
        previous = duplicate.status
        if previous == IssueStatus.OPEN and duplicate.first_response_at is None:
            if priority_service.first_response_at(db, duplicate) is None:
                duplicate.first_response_at = workflow_service.utcnow()
        duplicate.status = IssueStatus.MERGED
        duplicate.merged_into_id = target.id
        duplicate.updated_at = utcnow()
        db.add(workflow_service.StatusHistory(issue_id=duplicate.id, old_status=previous,
                new_status=IssueStatus.MERGED, changed_by_id=user.id, note=f"Merged into issue #{target.id}"))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return serialize_issue(crud.get_issue(db, duplicate.id), user, db)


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
    if issue.status not in (IssueStatus.OPEN, IssueStatus.ACKNOWLEDGED, IssueStatus.IN_PROGRESS):
        raise HTTPException(409, "Priority is frozen")

    try:
        score = priority_service.priority_score(db, issue)
        crud.update_issue_fields(db, issue, {"priority": priority_service.priority_tier(score)})
        db.commit()
    except Exception:
        db.rollback()
        raise

    return serialize_issue(crud.get_issue(db, issue.id), user, db)


def get_history(db, issue_id, user):
    issue = get_visible_issue(db, issue_id, user)
    history = []

    for h in crud.list_history(db, issue.id):
        item = StatusHistoryRead.model_validate(h)
        if issue.is_anonymous and h.changed_by_id == issue.creator_id:
            item.changed_by_id = None
        history.append(item)

    return history
