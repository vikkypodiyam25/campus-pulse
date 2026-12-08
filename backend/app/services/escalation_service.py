from fastapi import HTTPException

from app.core.constants import ReportStatus, Role
from app.models.abuse_report import AbuseReport
from app.models.comment import Comment
from app.models.issue import Issue
from app.utils.time_utils import utcnow


def escalate_issue(db, report_id: int, reason: str, actor):
    if actor.role != Role.ORG_ADMIN:
        raise HTTPException(status_code=403, detail="Only org admin can escalate reports")
    report = db.query(AbuseReport).filter(AbuseReport.id == report_id).first()
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.status != ReportStatus.PENDING:
        raise HTTPException(status_code=409, detail="Only pending reports can be escalated")
    issue_id = report.issue_id
    if issue_id is None and report.comment_id is not None:
        comment = db.query(Comment).filter(Comment.id == report.comment_id).first()
        issue_id = comment.issue_id if comment else None
    issue = db.query(Issue).filter(Issue.id == issue_id).first() if issue_id else None
    if issue is None:
        raise HTTPException(status_code=404, detail="Reported issue not found")
    old_status = issue.status
    if old_status not in ("open", "in_progress"):
        raise HTTPException(status_code=409, detail="Only open or in-progress issues can be escalated")
    issue.priority = "critical"
    issue.updated_at = utcnow()
    report.status = ReportStatus.REVIEWED
    report.reviewed_at = utcnow()
    from app.models.moderation import Moderation
    db.add(Moderation(
        report_id=report.id,
        actor_id=actor.id,
        action="approve",
        reason=reason,
    ))
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"report_id": report.id, "issue_id": issue.id, "reason": reason, "status": "escalated"}
