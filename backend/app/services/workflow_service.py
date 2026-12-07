"""Status workflow + history. Status update aur history write ek hi transaction mein."""
from typing import Optional

from fastapi import HTTPException, status

from app.core.constants import IssueStatus
from app.models.issue import Issue
from app.models.status_history import StatusHistory
from app.utils.time_utils import utcnow

# Transition table (Members 3-4 ko handoff mein share hogi)
ALLOWED_TRANSITIONS = {
    IssueStatus.OPEN: {IssueStatus.IN_PROGRESS, IssueStatus.CLOSED},
    IssueStatus.IN_PROGRESS: {IssueStatus.RESOLVED, IssueStatus.OPEN},
    IssueStatus.RESOLVED: {IssueStatus.CLOSED, IssueStatus.IN_PROGRESS},  # reopen allowed
    IssueStatus.CLOSED: set(),  # final
}


def can_transition(current: str, new: str) -> bool:
    return new in ALLOWED_TRANSITIONS.get(current, set())


def validate_transition(current: str, new: str) -> None:
    if new not in IssueStatus.ALL:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Unknown status '{new}'")
    if current == new:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Issue is already '{current}'")
    if not can_transition(current, new):
        allowed = sorted(ALLOWED_TRANSITIONS.get(current, set()))
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Cannot move from '{current}' to '{new}'. Allowed: {allowed or 'none (final status)'}",
        )


def record_initial_status(db, issue: Issue, actor_id: Optional[int]) -> StatusHistory:
    """Issue creation par pehli history entry (old_status = None). Commit caller karega."""
    entry = StatusHistory(
        issue_id=issue.id, old_status=None, new_status=issue.status,
        changed_by_id=actor_id, note="Issue created",
    )
    db.add(entry)
    return entry


def apply_status_change(
    db, issue: Issue, new_status: str, actor_id: Optional[int],
    note: Optional[str] = None, commit: bool = True,
) -> Issue:
    """Transition validate -> issue update -> history row -> ek commit (atomic)."""
    old_status = issue.status
    validate_transition(old_status, new_status)

    note = (note or "").strip() or None
    if old_status == IssueStatus.OPEN and new_status == IssueStatus.CLOSED and not note:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "A note (reason) is required to close an issue directly from 'open'",
        )

    try:
        now = utcnow()
        issue.status = new_status
        issue.updated_at = now
        if new_status == IssueStatus.RESOLVED:
            issue.resolved_at = now
        elif new_status in (IssueStatus.OPEN, IssueStatus.IN_PROGRESS):
            issue.resolved_at = None
        if new_status == IssueStatus.CLOSED:
            issue.closed_at = now

        db.add(StatusHistory(
            issue_id=issue.id, old_status=old_status, new_status=new_status,
            changed_by_id=actor_id, note=note,
        ))
        if commit:
            db.commit()
            db.refresh(issue)
        else:
            db.flush()
    except Exception:
        db.rollback()
        raise
    return issue
