"""Issue use cases: validation, campus scope, access checks. HTTP errors yahin se uthte hain."""
from typing import Optional

from fastapi import HTTPException, status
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


# ---------- access helpers ----------
def _is_org_admin(user) -> bool:
    return user.role == Role.ORG_ADMIN


def _can_see(user, issue: Issue) -> bool:
    if _is_org_admin(user):
        return True
    if issue.campus_id is None:
        return issue.creator_id == user.id
    return user.campus_id is not None and issue.campus_id == user.campus_id


def _can_manage(user, issue: Issue) -> bool:
    """Status/priority badalne ka haq: org admin, ya apne campus ka campus admin."""
    if _is_org_admin(user):
        return True
    return user.role == Role.CAMPUS_ADMIN and issue.campus_id == user.campus_id


def get_visible_issue(db, issue_id: int, user) -> Issue:
    issue = crud.get_issue(db, issue_id)
    # Scope ke bahar wale issue par bhi 404 -> existence leak nahi hoti
    if issue is None or not _can_see(user, issue):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Issue not found")
    return issue


def serialize_issue(issue: Issue, viewer) -> IssueRead:
    out = IssueRead.model_validate(issue)
    out.category_name = issue.category.name if issue.category else None
    # Anonymous issue: creator sirf owner ko dikhe (admin reveal flow Member 4 ka hai)
    if issue.is_anonymous and issue.creator_id != viewer.id:
        out.creator_id = None
    return out


# ---------- categories ----------
def list_categories(db, user, include_inactive: bool = False):
    return crud.list_categories(db, active_only=not (include_inactive and _is_org_admin(user)))


def create_category(db, data: CategoryCreate, user):
    if not _is_org_admin(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only org admin can create categories")
    if crud.get_category_by_name(db, data.name):
        raise HTTPException(status.HTTP_409_CONFLICT, "Category already exists")
    try:
        cat = crud.create_category(db, data.name, data.description)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Category already exists")
    db.refresh(cat)
    return cat


# ---------- issues ----------
def create_issue(db, data: IssueCreate, user) -> IssueRead:
    category = crud.get_category(db, data.category_id)
    if category is None or not category.is_active:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or inactive category")
    priority = priority_service.calculate_priority(
        upvote_count=0, age_days=0, category_name=category.name
    )
    try:
        issue = crud.create_issue(
            db, title=data.title, description=data.description,
            # Unlinked students can save private drafts; campus scope always comes from
            # the authenticated account and is never accepted from the client.
            category_id=category.id, campus_id=user.campus_id,
            creator_id=user.id, is_anonymous=data.is_anonymous, priority=priority,
        )
        workflow_service.record_initial_status(db, issue, user.id)
        db.commit()
    except Exception:
        db.rollback()
        raise
    issue = crud.get_issue(db, issue.id)
    return serialize_issue(issue, user)


def list_issues(
    db, user, *, status_filter: Optional[str] = None, priority: Optional[str] = None,
    category_id: Optional[int] = None, campus_id: Optional[int] = None,
    search: Optional[str] = None, sort: str = "newest", page: int = 1,
    page_size: int = 20, mine: bool = False,
) -> IssueListResponse:
    if status_filter and status_filter not in IssueStatus.ALL:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Invalid status '{status_filter}'")
    if priority and priority not in Priority.ALL:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Invalid priority '{priority}'")
    if sort not in SORT_OPTIONS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"sort must be one of {list(SORT_OPTIONS)}")
    page = max(page, 1)
    page_size = min(max(page_size, 1), MAX_PAGE_SIZE)

    # Campus scope DB query mein lagta hai: org admin => koi bhi campus, baaki => apna
    if _is_org_admin(user):
        scope_campus = campus_id
        creator_scope = user.id if mine else None
    else:
        scope_campus = user.campus_id
        # With no campus, the campus filter is intentionally absent at the SQL layer;
        # explicitly restrict the result to this student's own private drafts.
        creator_scope = user.id if mine or user.campus_id is None else None

    items, total = crud.list_issues(
        db, campus_id=scope_campus, creator_id=creator_scope,
        status=status_filter, priority=priority, category_id=category_id,
        search=(search or "").strip() or None, sort=sort, page=page, page_size=page_size,
    )
    return IssueListResponse(
        items=[serialize_issue(i, user) for i in items],
        total=total, page=page, page_size=page_size,
        total_pages=total_pages(total, page_size),
    )


def get_issue(db, issue_id: int, user) -> IssueRead:
    return serialize_issue(get_visible_issue(db, issue_id, user), user)


def update_issue(db, issue_id: int, data: IssueUpdate, user) -> IssueRead:
    issue = get_visible_issue(db, issue_id, user)
    if issue.creator_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the creator can edit this issue")
    if issue.status != IssueStatus.OPEN:
        raise HTTPException(status.HTTP_409_CONFLICT, "Only open issues can be edited")
    fields = data.model_dump(exclude_unset=True)
    if not fields:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Nothing to update")
    try:
        crud.update_issue_fields(db, issue, fields)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return serialize_issue(crud.get_issue(db, issue.id), user)


def delete_issue(db, issue_id: int, user) -> None:
    issue = get_visible_issue(db, issue_id, user)
    if issue.creator_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the creator can delete this issue")
    if issue.status != IssueStatus.OPEN:
        raise HTTPException(status.HTTP_409_CONFLICT, "Only open issues can be deleted")
    try:
        crud.delete_issue(db, issue)
        db.commit()
    except Exception:
        db.rollback()
        raise


def change_status(db, issue_id: int, data: StatusUpdate, user) -> IssueRead:
    issue = get_visible_issue(db, issue_id, user)
    if not _can_manage(user, issue):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only campus/org admin can change status")
    workflow_service.apply_status_change(db, issue, data.new_status, user.id, data.note)
    return serialize_issue(crud.get_issue(db, issue.id), user)


def set_priority(db, issue_id: int, data: PriorityUpdate, user) -> IssueRead:
    issue = get_visible_issue(db, issue_id, user)
    if not _can_manage(user, issue):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only campus/org admin can change priority")
    try:
        crud.update_issue_fields(db, issue, {"priority": data.priority})
        db.commit()
    except Exception:
        db.rollback()
        raise
    return serialize_issue(crud.get_issue(db, issue.id), user)


def recalculate_priority(db, issue_id: int, user) -> IssueRead:
    issue = get_visible_issue(db, issue_id, user)
    if not _can_manage(user, issue):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only campus/org admin can recalculate priority")
    if issue.status in (IssueStatus.RESOLVED, IssueStatus.CLOSED):
        raise HTTPException(status.HTTP_409_CONFLICT, "Priority of resolved/closed issues is frozen")
    new_priority = priority_service.calculate_priority(
        upvote_count=crud.count_upvotes(db, issue.id),
        age_days=days_since(issue.created_at),
        category_name=issue.category.name if issue.category else None,
    )
    try:
        crud.update_issue_fields(db, issue, {"priority": new_priority})
        db.commit()
    except Exception:
        db.rollback()
        raise
    return serialize_issue(crud.get_issue(db, issue.id), user)


def get_history(db, issue_id: int, user):
    issue = get_visible_issue(db, issue_id, user)
    out = []
    for h in crud.list_history(db, issue.id):
        item = StatusHistoryRead.model_validate(h)
        # Anonymous issue ki creation entry se creator leak na ho
        if issue.is_anonymous and h.old_status is None and issue.creator_id != user.id:
            item.changed_by_id = None
        out.append(item)
    return out
