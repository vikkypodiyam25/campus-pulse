from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.abuse_report import AbuseReport
from app.models.campus import Campus
from app.models.comment import Comment
from app.models.issue import Issue
from app.models.user import User
from app.schemas.report import AbuseReportCreate, ReportFilter


def create_abuse_report(
    db: Session,
    reporter_id: int,
    report_data: AbuseReportCreate,
    reporter: User | None = None,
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
        status="pending",
    )
    try:
        db.add(new_report)
        db.commit()
        db.refresh(new_report)
    except Exception:
        db.rollback()
        raise
    return new_report


def _scoped_report_query(db: Session, current_user: User):
    query = db.query(AbuseReport).join(
        User,
        AbuseReport.reporter_id == User.id,
    ).outerjoin(Campus, User.campus_id == Campus.id)

    if current_user.role == "student":
        return query.filter(AbuseReport.reporter_id == current_user.id)
    if current_user.role == "campus_admin":
        if current_user.campus_id is None:
            raise HTTPException(status_code=403, detail="Campus scope is required")
        return query.filter(User.campus_id == current_user.campus_id)
    if current_user.role == "org_admin":
        if current_user.campus_id is None:
            raise HTTPException(status_code=403, detail="Organization scope is required")
        campus = db.query(Campus).filter(Campus.id == current_user.campus_id).first()
        if campus is None or campus.organization is None:
            raise HTTPException(status_code=403, detail="Organization scope is required")
        return query.filter(Campus.organization == campus.organization)
    raise HTTPException(status_code=403, detail="Not authorized to view abuse reports")


def apply_report_filters(query, report_filter: ReportFilter):
    if report_filter.campus_id is not None:
        query = query.filter(User.campus_id == report_filter.campus_id)
    if report_filter.status is not None:
        query = query.filter(AbuseReport.status == report_filter.status)
    if report_filter.start_date is not None:
        query = query.filter(AbuseReport.created_at >= report_filter.start_date)
    if report_filter.end_date is not None:
        query = query.filter(AbuseReport.created_at <= report_filter.end_date)
    return query


def validate_admin_campus_scope(db: Session, current_user: User, campus_id: int | None):
    if campus_id is None:
        return
    if current_user.role == "campus_admin" and current_user.campus_id != campus_id:
        raise HTTPException(status_code=403, detail="Campus outside your scope")
    if current_user.role == "org_admin":
        if current_user.campus_id is None:
            raise HTTPException(status_code=403, detail="Organization scope is required")
        current_campus = db.query(Campus).filter(Campus.id == current_user.campus_id).first()
        requested_campus = db.query(Campus).filter(Campus.id == campus_id).first()
        if (
            current_campus is None
            or requested_campus is None
            or current_campus.organization is None
            or requested_campus.organization != current_campus.organization
        ):
            raise HTTPException(status_code=403, detail="Campus outside your organization scope")


def list_abuse_reports(
    db: Session,
    current_user: User,
    report_filter: ReportFilter,
    skip: int = 0,
    limit: int = 20,
):
    validate_admin_campus_scope(db, current_user, report_filter.campus_id)
    query = apply_report_filters(_scoped_report_query(db, current_user), report_filter)
    return query.order_by(AbuseReport.created_at.desc()).offset(skip).limit(limit).all()


def get_report_analytics(db: Session, current_user: User, report_filter: ReportFilter):
    validate_admin_campus_scope(db, current_user, report_filter.campus_id)
    query = apply_report_filters(_scoped_report_query(db, current_user), report_filter)
    rows = query.with_entities(
        func.count(AbuseReport.id).label("total"),
        func.count().filter(AbuseReport.status == "pending").label("pending"),
        func.count().filter(AbuseReport.status == "reviewed").label("reviewed"),
        func.count().filter(AbuseReport.status == "dismissed").label("dismissed"),
    ).one()
    return {
        "total_reports": rows.total,
        "pending_reports": rows.pending,
        "reviewed_reports": rows.reviewed,
        "dismissed_reports": rows.dismissed,
    }
