from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.schemas.moderation import EscalationSchema
from app.services.escalation_service import escalate_issue

router = APIRouter()

@router.post("/escalations")
def escalate(data: EscalationSchema, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return escalate_issue(db, data.report_id, data.reason, user)
