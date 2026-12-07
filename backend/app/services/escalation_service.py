def escalate_issue(db, report_id, reason):
    escalation = {
        "report_id": report_id,
        "reason": reason,
        "status": "open"
    }
    
    return escalation