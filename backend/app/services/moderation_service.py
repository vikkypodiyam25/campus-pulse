from fastapi import HTTPException
from app.models.moderation import Moderation
from app.models.abuse_report import AbuseReport
from app.core.constants import ReportStatus
from app.utils.time_utils import utcnow
from app.models.comment import Comment
from app.models.issue import Issue


def review_report(db, report_id, actor_id, action, reason):
    report = db.query(AbuseReport).filter(AbuseReport.id == report_id).first()
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.status != ReportStatus.PENDING:
        raise HTTPException(status_code=409, detail="Report has already been reviewed")

    record = Moderation(report_id=report_id, actor_id=actor_id, action=action, reason=reason)
    report.status = ReportStatus.REVIEWED if action == "approve" else ReportStatus.DISMISSED
    report.reviewed_at = utcnow()
    issue = db.query(Issue).filter(Issue.id == report.issue_id).first() if report.issue_id else None
    comment = db.query(Comment).filter(Comment.id == report.comment_id).first() if report.comment_id else None
    target = issue or comment
    if target and action == "reject":
        target.is_removed = True
        if issue:
            issue.is_hidden = True
    elif target and action == "approve":
        target.is_hidden = False
        if issue:
            issue.is_hidden = False
    try:
        db.add(record)
        db.commit()
        db.refresh(record)
    except Exception:
        db.rollback()
        raise
    return record
