"""Rule based issue score and overdue/escalation calculations."""
from datetime import timedelta

from sqlalchemy import func

from app.core.constants import IssueStatus as S
from app.models.comment import Comment
from app.models.user import User
from app.models.issue import Issue
from app.models.status_history import StatusHistory
from app.models.upvote import Upvote
from app.utils.time_utils import ensure_utc, utcnow

FIRST_RESPONSE_TARGET = timedelta(hours=24)
RESOLVE_TARGET = timedelta(days=7)


def _aware(value):
    return ensure_utc(value) if value else None


def first_response_at(db, issue):
    if issue.first_response_at:
        return _aware(issue.first_response_at)
    status_response = db.query(func.min(StatusHistory.created_at)).join(User, User.id == StatusHistory.changed_by_id).filter(
        StatusHistory.issue_id == issue.id,
        StatusHistory.old_status == S.OPEN,
        User.role.in_(("campus_admin", "org_admin")),
    ).scalar()
    public_comment = db.query(func.min(Comment.created_at)).join(User, User.id == Comment.user_id).filter(
        Comment.issue_id == issue.id, Comment.is_internal.is_(False), Comment.is_removed.is_(False),
        User.role.in_(("campus_admin", "org_admin")),
    ).scalar()
    candidates = [_aware(t) for t in (status_response, public_comment) if t]
    return min(candidates) if candidates else None


def overdue_state(db, issue, now=None):
    now = _aware(now or utcnow())
    raised = _aware(issue.created_at)
    first = first_response_at(db, issue)
    first_overdue = first is None and now - raised > FIRST_RESPONSE_TARGET
    baseline = _aware(issue.last_reopened_at) or raised
    resolve_overdue = issue.status not in (S.RESOLVED, S.CLOSED, S.MERGED) and now - baseline > RESOLVE_TARGET
    active = issue.status not in (S.RESOLVED, S.CLOSED, S.MERGED)
    escalated_first = active and first is None and now - raised > FIRST_RESPONSE_TARGET + timedelta(hours=12)
    escalated_resolve = active and now - baseline > RESOLVE_TARGET + timedelta(hours=24)
    reason = None
    if escalated_first:
        reason = "No first response within target + 12 hours"
    elif escalated_resolve:
        reason = "Unresolved beyond target + 24 hours"
    return {
        "first_response_at": first,
        "first_response_overdue": first_overdue,
        "resolve_overdue": resolve_overdue,
        "is_overdue": first_overdue or resolve_overdue,
        "is_escalated": escalated_first or escalated_resolve,
        "escalation_reason": reason,
    }


def priority_score(db, issue, now=None):
    now = _aware(now or utcnow())
    category = issue.category.name if issue.category else ""
    severity = 5 if any(term in category.casefold() for term in ("safety", "health", "harass")) else 1
    cutoff7 = now - timedelta(days=7)
    cutoff14 = now - timedelta(days=14)
    recent = db.query(func.count(Upvote.id)).filter(Upvote.issue_id == issue.id, Upvote.created_at > cutoff7).scalar() or 0
    mid = db.query(func.count(Upvote.id)).filter(Upvote.issue_id == issue.id, Upvote.created_at <= cutoff7, Upvote.created_at > cutoff14).scalar() or 0
    old = db.query(func.count(Upvote.id)).filter(Upvote.issue_id == issue.id, Upvote.created_at <= cutoff14).scalar() or 0
    age_points = min(max(int((now - _aware(issue.created_at)).total_seconds() // 86400), 0), 20)
    overdue = overdue_state(db, issue, now)["is_overdue"]
    return severity * 10 + recent + mid * 0.5 + old * 0.25 + age_points + (10 if overdue else 0)


def calculate_priority(*, upvote_count=0, age_days=0, category_name=None, overdue=False, severity=None):
    """Map the supplied rule score (or database-free equivalent) into display tiers."""
    category = (category_name or "").casefold()
    severity = severity if severity is not None else (5 if any(t in category for t in ("safety", "health", "harass")) else 1)
    score = severity * 10 + upvote_count + min(max(age_days, 0), 20) + (10 if overdue else 0)
    if score >= 50:
        return "critical"
    if score >= 35:
        return "high"
    if score >= 20:
        return "medium"
    return "low"


def priority_tier(score):
    if score >= 50:
        return "critical"
    if score >= 35:
        return "high"
    if score >= 20:
        return "medium"
    return "low"
