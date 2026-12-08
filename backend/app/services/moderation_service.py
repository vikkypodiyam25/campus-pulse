from fastapi import HTTPException
from app.models.moderation import Moderation
from app.models.abuse_report import AbuseReport
from app.core.constants import ReportStatus
from app.utils.time_utils import utcnow


def review_report(db, report_id, actor_id, action, reason):
    report = db.query(AbuseReport).filter(AbuseReport.id == report_id).first()
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.status != ReportStatus.PENDING:
        raise HTTPException(status_code=409, detail="Report has already been reviewed")

    record = Moderation(report_id=report_id, actor_id=actor_id, action=action, reason=reason)
    report.status = ReportStatus.REVIEWED if action == "approve" else ReportStatus.DISMISSED
    report.reviewed_at = utcnow()
    try:
        db.add(record)
        db.commit()
        db.refresh(record)
    except Exception:
        db.rollback()
        raise
    return record
