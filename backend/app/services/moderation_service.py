from fastapi import HTTPException
from app.models.moderation import Moderation

def review_report(db, report_id, actor_id, action, reason):
    
    if action not in ["approve", "reject"]:
        raise HTTPException(status_code=400, detail="Invalid action.")
    
    record = Moderation(report_id=report_id, actor_id=actor_id, action=action, reason=reason)
    db.add(record)
    db.commit()
    db.refresh(record)
    
    return record
