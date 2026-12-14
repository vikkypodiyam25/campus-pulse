"""Issue HTTP endpoints. Sirf HTTP layer: validation schemas mein, rules services mein."""
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.schemas.issue import (
    CategoryCreate, CategoryRead, IssueCreate, IssueListResponse, IssueRead,
    IssueUpdate, PriorityUpdate, StatusHistoryRead, StatusUpdate,
)
from app.services import issue_service
from app.core.constants import Role
from app.models.abuse_report import AbuseReport
from app.models.reveal_log import RevealLog
from app.models.user import User
from app.schemas.issue import RevealRequest

router = APIRouter(prefix="/issues", tags=["Issues"])


@router.get("/categories", response_model=List[CategoryRead])
def list_categories(include_inactive: bool = False, db: Session = Depends(get_db),
                    user=Depends(get_current_user)):
    return issue_service.list_categories(db, user, include_inactive)


@router.post("/categories", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(data: CategoryCreate, db: Session = Depends(get_db),
                    user=Depends(get_current_user)):
    return issue_service.create_category(db, data, user)


@router.post("", response_model=IssueRead, status_code=status.HTTP_201_CREATED)
def create_issue(data: IssueCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return issue_service.create_issue(db, data, user)


@router.get("", response_model=IssueListResponse)
def list_issues(
    status_filter: Optional[str] = Query(None, alias="status"),
    priority: Optional[str] = None,
    category_id: Optional[int] = None,
    campus_id: Optional[int] = None,   # sirf org admin ke liye asar karta hai
    search: Optional[str] = Query(None, max_length=100),
    sort: str = "newest",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    return issue_service.list_issues(
        db, user, status_filter=status_filter, priority=priority, category_id=category_id,
        campus_id=campus_id, search=search, sort=sort, page=page, page_size=page_size,
    )


@router.get("/mine", response_model=IssueListResponse)
def my_issues(
    status_filter: Optional[str] = Query(None, alias="status"),
    sort: str = "newest",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    return issue_service.list_issues(
        db, user, status_filter=status_filter, sort=sort, page=page,
        page_size=page_size, mine=True,
    )


@router.get("/{issue_id}", response_model=IssueRead)
def get_issue(issue_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return issue_service.get_issue(db, issue_id, user)


@router.patch("/{issue_id}", response_model=IssueRead)
def update_issue(issue_id: int, data: IssueUpdate, db: Session = Depends(get_db),
                 user=Depends(get_current_user)):
    return issue_service.update_issue(db, issue_id, data, user)


@router.delete("/{issue_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_issue(issue_id: int, db: Session = Depends(get_db),
                 user=Depends(get_current_user)):
    issue_service.delete_issue(db, issue_id, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/{issue_id}/status", response_model=IssueRead)
def change_status(issue_id: int, data: StatusUpdate, db: Session = Depends(get_db),
                  user=Depends(get_current_user)):
    return issue_service.change_status(db, issue_id, data, user)


@router.post("/{issue_id}/merge/{target_id}", response_model=IssueRead)
def merge_issue(issue_id: int, target_id: int, db: Session = Depends(get_db),
                user=Depends(get_current_user)):
    return issue_service.merge_issue(db, issue_id, target_id, user)


@router.patch("/{issue_id}/priority", response_model=IssueRead)
def set_priority(issue_id: int, data: PriorityUpdate, db: Session = Depends(get_db),
                 user=Depends(get_current_user)):
    return issue_service.set_priority(db, issue_id, data, user)


@router.post("/{issue_id}/recalculate-priority", response_model=IssueRead)
def recalculate_priority(issue_id: int, db: Session = Depends(get_db),
                         user=Depends(get_current_user)):
    return issue_service.recalculate_priority(db, issue_id, user)


@router.get("/{issue_id}/history", response_model=List[StatusHistoryRead])
def issue_history(issue_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return issue_service.get_history(db, issue_id, user)


@router.post("/{issue_id}/reveal-reporter")
def reveal_reporter(issue_id: int, data: RevealRequest, db: Session = Depends(get_db),
                    user=Depends(get_current_user)):
    if user.role != Role.ORG_ADMIN:
        raise HTTPException(status_code=403, detail="Only org admin can reveal a reporter")
    issue = issue_service.get_visible_issue(db, issue_id, user)
    if not issue.is_anonymous:
        raise HTTPException(status_code=409, detail="This report is not anonymous")
    if not db.query(AbuseReport).filter(AbuseReport.issue_id == issue_id).first():
        raise HTTPException(status_code=403, detail="An abuse report is required before revealing the reporter")
    db.add(RevealLog(issue_id=issue_id, revealed_by_id=user.id, reason=data.reason))
    db.commit()
    reporter = db.query(User).filter(User.id == issue.creator_id).first()
    return {
        "issue_id": issue_id,
        "reporter_id": issue.creator_id,
        "reporter_name": reporter.name if reporter else None,
        "reason": data.reason,
    }
