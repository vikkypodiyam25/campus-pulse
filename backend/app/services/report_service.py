from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.abuse_report import AbuseReport
from app.models.comment import Comment
from app.models.issue import Issue
from app.schemas.report import AbuseReportCreate

def create_abuse_report(
    db: Session,
    reporter_id: int,
    report_data: AbuseReportCreate,
    reporter=None,
):
    if report_data.issue_id is not None:
        target = db.query(Issue).filter(Issue.id == report_data.issue_id).first()
        if target is None:
            raise HTTPException(status_code=404, detail="Issue not found")
        if reporter is not None and reporter.role != "org_admin":
            if target.campus_id is None:
                visible = target.creator_id == reporter.id
            else:
                visible = target.campus_id == reporter.campus_id
            if not visible:
                raise HTTPException(status_code=404, detail="Issue not found")
    else:
        target = db.query(Comment).filter(Comment.id == report_data.comment_id).first()
        if target is None:
            raise HTTPException(status_code=404, detail="Comment not found")
        comment_issue = db.query(Issue).filter(Issue.id == target.issue_id).first()
        outside_campus = False
        if reporter is not None and comment_issue is not None and reporter.role != "org_admin":
            if comment_issue.campus_id is None:
                outside_campus = comment_issue.creator_id != reporter.id
            else:
                outside_campus = comment_issue.campus_id != reporter.campus_id
        if comment_issue is None or outside_campus:
            raise HTTPException(status_code=404, detail="Comment not found")

    new_report = AbuseReport(
        reporter_id=reporter_id,
        issue_id=report_data.issue_id,
        comment_id=report_data.comment_id,
        reason=report_data.reason,
        description=report_data.description,
        status="pending"
    )

    try:
        db.add(new_report)
        db.commit()
        db.refresh(new_report)
    except Exception:
        db.rollback()
        raise

    return new_report
