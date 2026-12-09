from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.api.dependencies import get_current_user
from app.schemas.report import (AbuseReportCreate, AbuseReportResponse)
from app.services.report_service import create_abuse_report
from app.models.abuse_report import AbuseReport
from app.core.constants import Role, ReportStatus

router = APIRouter(
    prefix="/reports",
    tags=["Abuse Reports"]
)


@router.get("/", response_model=list[AbuseReportResponse])
def list_reports(
    report_status: str = Query(default=ReportStatus.PENDING, alias="status"),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if current_user.role != Role.ORG_ADMIN:
        raise HTTPException(status_code=403, detail="Only org admin can view reports")
    if report_status not in ReportStatus.ALL:
        raise HTTPException(status_code=400, detail="Invalid report status")
    return db.query(AbuseReport).filter(
        AbuseReport.status == report_status
    ).order_by(AbuseReport.created_at.desc()).all()

@router.post(
    "/",
    response_model=AbuseReportResponse,
    status_code=status.HTTP_201_CREATED
)
def submit_abuse_report(
    report_data: AbuseReportCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    try:
        report = create_abuse_report(
            db=db,
            reporter_id=current_user.id,
            report_data=report_data,
            reporter=current_user,
        )
        return report

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error)
        )
