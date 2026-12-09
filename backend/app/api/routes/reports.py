from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.database import get_db
from app.models.user import User
from app.schemas.report import (
    AbuseReportCreate,
    AbuseReportResponse,
    ReportAnalyticsResponse,
    ReportFilter,
)
from app.services.report_service import (
    create_abuse_report,
    get_report_analytics,
    list_abuse_reports,
)


router = APIRouter(prefix="/api/reports", tags=["Abuse Reports"])


@router.post("/", response_model=AbuseReportResponse, status_code=status.HTTP_201_CREATED)
def submit_abuse_report(
    report_data: AbuseReportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return create_abuse_report(db, current_user.id, report_data, current_user)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.get("/", response_model=list[AbuseReportResponse])
def get_abuse_reports(
    report_filter: ReportFilter = Depends(),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_abuse_reports(db, current_user, report_filter, skip, limit)


@router.get("/analytics", response_model=ReportAnalyticsResponse)
def get_abuse_report_analytics(
    report_filter: ReportFilter = Depends(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_report_analytics(db, current_user, report_filter)
