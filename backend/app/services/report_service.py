from fastapi import HTTPException
from sqlalchemy import func, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from app.models.abuse_report import AbuseReport
from app.models.campus import Campus
from app.models.user import User
from app.schemas.report import AbuseReportCreate, ReportFilter

def ensure_issue_exists(db: Session, issue_id: int) -> None:
    try:
        exists = db.scalar(
            text("SELECT 1 FROM issues WHERE id = :target_id"),
            {"target_id": issue_id},
        )
    except SQLAlchemyError:
        exists = None
    if exists is None:
        raise ValueError("Issue not found")


def ensure_comment_exists(db: Session, comment_id: int) -> None:
    exists = db.scalar(
        text("SELECT 1 FROM comments WHERE id = :target_id"),
        {"target_id": comment_id},
    )
    if exists is None:
        raise ValueError("Comment not found")


def create_abuse_report(db: Session, reporter_id: int, report_data: AbuseReportCreate):
    if report_data.issue_id is not None:
        ensure_issue_exists(db, report_data.issue_id)
    else:
        ensure_comment_exists(db, report_data.comment_id)

    new_report = AbuseReport(
        reporter_id=reporter_id,
        issue_id=report_data.issue_id,
        comment_id=report_data.comment_id,
        reason=report_data.reason,
        description=report_data.description,
        status="pending",
    )

    db.add(new_report)
    db.commit()
    db.refresh(new_report)
    return new_report


def _scoped_report_query(db: Session, current_user: User):
    query = db.query(AbuseReport).join(
        User,
        AbuseReport.reporter_id == User.id,
    ).outerjoin(Campus, User.campus_id == Campus.id)

    role = current_user.role

    if role == "student":
        return query.filter(AbuseReport.reporter_id == current_user.id)

    if role == "campus_admin":
        if current_user.campus_id is None:
            raise HTTPException(status_code=403, detail="Campus scope is required")
        return query.filter(User.campus_id == current_user.campus_id)

    if role == "org_admin":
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

    if current_user.role == "campus_admin":
        if current_user.campus_id != campus_id:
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
    query = _scoped_report_query(db, current_user)
    query = apply_report_filters(query, report_filter)
    return query.order_by(AbuseReport.created_at.desc()).offset(skip).limit(limit).all()


def get_report_analytics(db: Session, current_user: User, report_filter: ReportFilter):
    validate_admin_campus_scope(db, current_user, report_filter.campus_id)
    query = _scoped_report_query(db, current_user)
    query = apply_report_filters(query, report_filter)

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