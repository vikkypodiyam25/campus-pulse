from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.schemas.moderation import EscalationSchema
from app.services.escalation_service import escalate_issue
from app.models.issue import Issue
from app.core.constants import Role
from app.services.priority_service import overdue_state

router = APIRouter()


@router.get("/escalations")
def list_escalated_issues(db: Session = Depends(get_db), user=Depends(get_current_user)):
    if user.role != Role.ORG_ADMIN:
        raise HTTPException(status_code=403, detail="Only org admin can view escalations")
    issues = db.query(Issue).filter(Issue.status.notin_(("resolved", "closed", "merged"))).all()
    rows = []
    for issue in issues:
        state = overdue_state(db, issue)
        if state["is_escalated"]:
            rows.append({"issue_id": issue.id, "campus_id": issue.campus_id,
                         "title": issue.title, "status": issue.status,
                         "reason": state["escalation_reason"], "created_at": issue.created_at})
    rows.sort(key=lambda row: row["created_at"])
    return rows

@router.post("/escalations")
def escalate(data: EscalationSchema, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return escalate_issue(db, data.report_id, data.reason, user)
