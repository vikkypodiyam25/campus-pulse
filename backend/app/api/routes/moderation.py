from fastapi import APIRouter, Depends
from app.db.database import get_db
from app.schemas.moderation import ModerationSchema
from app.services.moderation_service import review_report

router = APIRouter()

@router.post("/moderate")
def moderate_report(data: ModerationSchema, db=Depends(get_db)):
    return review_report(db, data.report_id, data.actor_id, data.action, data.reason)
