from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.api.dependencies import get_current_user
from app.schemas.report import (AbuseReportCreate, AbuseReportResponse)
from app.services.report_service import create_abuse_report

router = APIRouter(
    prefix="/reports",
    tags=["Abuse Reports"]
)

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
