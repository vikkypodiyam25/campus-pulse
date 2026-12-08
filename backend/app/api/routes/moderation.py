from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.dependencies import get_current_user, get_db
from app.core.constants import Role
from app.schemas.moderation import ModerationResponse, ModerationSchema
from app.services.moderation_service import review_report

router = APIRouter()

@router.post("/moderate", response_model=ModerationResponse)
def moderate_report(data: ModerationSchema, db: Session = Depends(get_db),
                    current_user=Depends(get_current_user)):
    if current_user.role != Role.ORG_ADMIN:
        raise HTTPException(status_code=403, detail="Only org admin can moderate reports")
    return review_report(db, data.report_id, current_user.id, data.action, data.reason)
