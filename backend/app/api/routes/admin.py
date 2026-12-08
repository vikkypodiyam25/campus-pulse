from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.core.constants import Role, ReportStatus
from app.models.abuse_report import AbuseReport
from app.models.issue import Issue
from app.models.user import User

router = APIRouter()


@router.get("/admin/dashboard")
def get_admin_dashboard(db: Session = Depends(get_db), user=Depends(get_current_user)):
    if user.role != Role.ORG_ADMIN:
        raise HTTPException(status_code=403, detail="Only org admin can view dashboard")
    return {
        "message": "Welcome Admin",
        "status": "Success",
        "total_users": db.query(User).count(),
        "total_issues": db.query(Issue).count(),
        "pending_reports": db.query(AbuseReport).filter(AbuseReport.status == ReportStatus.PENDING).count(),
    }
