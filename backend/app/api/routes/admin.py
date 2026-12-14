from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.core.constants import Role, ReportStatus
from app.models.abuse_report import AbuseReport
from app.models.issue import Issue
from app.models.user import User
from app.models.campus import Campus
from app.models.status_history import StatusHistory
from app.models.comment import Comment
from app.core.constants import IssueStatus
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from statistics import median
from fastapi import Query
from app.services.priority_service import overdue_state
from app.models.category import Category

router = APIRouter()


@router.get("/admin/analytics/weekly")
def campus_weekly_report(campus_id: int = Query(gt=0), week_start: str = Query(),
                         db: Session = Depends(get_db), user=Depends(get_current_user)):
    try:
        start_date = datetime.strptime(week_start, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=422, detail="week_start must be YYYY-MM-DD")
    if start_date.weekday() != 0:
        raise HTTPException(status_code=422, detail="week_start must be a Monday in IST")
    ist = ZoneInfo("Asia/Kolkata")
    start = datetime.combine(start_date, datetime.min.time(), tzinfo=ist).astimezone(timezone.utc)
    end = start + timedelta(days=7)
    campus = db.query(Campus).filter(Campus.id == campus_id).first()
    if campus is None or (user.role == Role.CAMPUS_ADMIN and user.campus_id != campus_id) or (user.role == Role.STUDENT and user.campus_id != campus_id):
        raise HTTPException(status_code=404, detail="Campus not found")
    if user.role not in (Role.ORG_ADMIN, Role.CAMPUS_ADMIN):
        raise HTTPException(status_code=403, detail="Only staff can view weekly reports")
    issues = db.query(Issue).filter(Issue.campus_id == campus_id).all()
    raised = [i for i in issues if start <= (i.created_at.replace(tzinfo=timezone.utc) if i.created_at.tzinfo is None else i.created_at) < end]
    raised_ids = [i.id for i in raised]
    resolution_events = []
    for issue in issues:
        history = db.query(StatusHistory).filter(StatusHistory.issue_id == issue.id).order_by(StatusHistory.created_at.asc(), StatusHistory.id.asc()).all()
        baseline = issue.created_at.replace(tzinfo=timezone.utc) if issue.created_at.tzinfo is None else issue.created_at
        found_resolution = False
        for event in history:
            event_time = event.created_at.replace(tzinfo=timezone.utc) if event.created_at.tzinfo is None else event.created_at
            if event.old_status == IssueStatus.RESOLVED and event.new_status == IssueStatus.OPEN:
                baseline = event_time
            elif event.new_status == IssueStatus.RESOLVED:
                found_resolution = True
                if start <= event_time < end:
                    resolution_events.append((issue.id, baseline, event_time))
        if not found_resolution and issue.resolved_at:
            resolved = issue.resolved_at.replace(tzinfo=timezone.utc) if issue.resolved_at.tzinfo is None else issue.resolved_at
            if start <= resolved < end:
                resolution_events.append((issue.id, baseline, resolved))
    first_hours, resolve_hours = [], []
    for issue in raised:
        response = overdue_state(db, issue)["first_response_at"]
        created = issue.created_at.replace(tzinfo=timezone.utc) if issue.created_at.tzinfo is None else issue.created_at
        if response:
            first_hours.append((response - created).total_seconds() / 3600)
    for _, baseline, resolved in resolution_events:
        resolve_hours.append((resolved - baseline).total_seconds() / 3600)
    from sqlalchemy import func
    top_categories = db.query(Category.name, func.count(Issue.id).label("n")).join(Issue).filter(
        Issue.id.in_(raised_ids) if raised_ids else Issue.id == -1
    ).group_by(Category.name).order_by(func.count(Issue.id).desc(), Category.name.asc()).limit(3).all()
    now = datetime.now(timezone.utc)
    current = [i for i in issues if i.created_at and (i.created_at.replace(tzinfo=timezone.utc) if i.created_at.tzinfo is None else i.created_at) <= now]
    return {
        "campus_id": campus_id, "week_start": start_date.isoformat(),
        "week_end": (start_date + timedelta(days=6)).isoformat(),
        "issues_raised": len(raised),
        "issues_resolved": len({issue_id for issue_id, _, _ in resolution_events}),
        "median_hours_to_first_response": median(first_hours) if first_hours else None,
        "median_hours_to_resolve": median(resolve_hours) if resolve_hours else None,
        "overdue_now": sum(overdue_state(db, i)["is_overdue"] for i in current),
        "escalated_now": sum(overdue_state(db, i)["is_escalated"] for i in current),
        "top_categories": [{"category": name, "issues_raised": count} for name, count in top_categories],
    }


@router.get("/admin/dashboard")
def get_admin_dashboard(db: Session = Depends(get_db), user=Depends(get_current_user)):
    if user.role != Role.ORG_ADMIN:
        raise HTTPException(status_code=403, detail="Only org admin can view dashboard")
    return {
        "message": "Welcome Admin",
        "status": "Success",
        "total_users": db.query(User).count(),
        "total_issues": db.query(Issue).count(),
        "pending_reports": db.query(AbuseReport).filter(AbuseReport.status == ReportStatus.PENDING).count(),
    }
