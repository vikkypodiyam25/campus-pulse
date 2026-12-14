"""Status transitions and their durable audit trail."""
from datetime import timedelta

from fastapi import HTTPException

from app.core.constants import IssueStatus as S
from app.models.status_history import StatusHistory
from app.utils.time_utils import ensure_utc, utcnow

ALLOWED_TRANSITIONS = {
    S.OPEN: {S.ACKNOWLEDGED},
    S.ACKNOWLEDGED: {S.IN_PROGRESS},
    S.IN_PROGRESS: {S.RESOLVED},
    S.RESOLVED: {S.CLOSED, S.OPEN},
    S.CLOSED: set(),
    S.MERGED: set(),
}


def can_transition(current: str, new: str) -> bool:
    return new in ALLOWED_TRANSITIONS.get(current, set())


def validate_transition(current: str, new: str) -> None:
    if current == new or not can_transition(current, new):
        raise HTTPException(409, f"Cannot move issue from '{current}' to '{new}'")


def record_initial_status(db, issue, actor_id):
    row = StatusHistory(issue_id=issue.id, old_status=None, new_status=issue.status,
                        changed_by_id=actor_id, note="Issue created")
    db.add(row)
    return row


def apply_status_change(db, issue, new_status, actor_id, note=None, *, commit=True,
                        allow_owner_reopen=False):
    old = issue.status
    validate_transition(old, new_status)
    now = utcnow()
    note = (note or "").strip() or None
    if new_status == S.RESOLVED and (note is None or len(note) < 10):
        raise HTTPException(422, "Resolving an issue requires a note of at least 10 characters")
    if old == S.RESOLVED and new_status == S.OPEN:
        resolved_at = ensure_utc(issue.resolved_at)
        if not allow_owner_reopen:
            raise HTTPException(403, "Only the issue reporter can reopen a resolved issue")
        if resolved_at is None or now - resolved_at > timedelta(days=7):
            raise HTTPException(409, "The 7-day reopen window has expired")

    try:
        issue.status = new_status
        issue.updated_at = now
        if old == S.OPEN and new_status != S.OPEN and issue.first_response_at is None:
            from app.services.priority_service import first_response_at
            if first_response_at(db, issue) is None:
                issue.first_response_at = now
        if new_status == S.RESOLVED:
            issue.resolved_at = now
        elif old == S.RESOLVED and new_status == S.OPEN:
            issue.resolved_at = None
            issue.last_reopened_at = now
        if new_status == S.CLOSED:
            issue.closed_at = now
        db.add(StatusHistory(issue_id=issue.id, old_status=old, new_status=new_status,
                             changed_by_id=actor_id, note=note, created_at=now))
        if commit:
            db.commit()
            db.refresh(issue)
        else:
            db.flush()
    except Exception:
        db.rollback()
        raise
    return issue
