from sqlalchemy.orm import Session
from app.models.abuse_report import AbuseReport
from app.schemas.report import AbuseReportCreate

def create_abuse_report(
    db: Session,
    reporter_id: int,
    report_data: AbuseReportCreate
):
    # Create a new abuse report
    new_report = AbuseReport(
        reporter_id=reporter_id,
        issue_id=report_data.issue_id,
        comment_id=report_data.comment_id,
        reason=report_data.reason,
        description=report_data.description,
        status="pending"
    )

    # Save report in database
    db.add(new_report)
    db.commit()

    # Get saved report with database-generated values
    db.refresh(new_report)

    return new_report