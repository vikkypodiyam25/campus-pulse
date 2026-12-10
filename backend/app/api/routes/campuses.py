

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.api.dependencies import get_current_user
from app.core.constants import Role
from app.models.campus import Campus

from app.db.database import get_db
from app.schemas.campus import CampusCreate, CampusUpdate, CampusResponse, CampusRequestCreate, CampusRequestResponse
from app.models.campus_request import CampusRequest
from app.models.user import User
from app.crud.campus import (
    create_campus,
    get_all_campuses,
    get_campus_by_id,
    update_campus,
)

router = APIRouter(
    prefix="/api/campuses",
    tags=["Campuses"]
)


def require_org_admin(user=Depends(get_current_user)):
    if user.role != Role.ORG_ADMIN:
        raise HTTPException(status_code=403, detail="Only org admin can manage campuses")
    return user


# Create a new campus
@router.post("/", response_model=CampusResponse, status_code=201)
def create_new_campus(
    campus_data: CampusCreate,
    db: Session = Depends(get_db),
    _admin=Depends(require_org_admin),
):
    campus = create_campus(
        db=db,
        name=campus_data.name,
        organization=campus_data.organization
    )
    return campus


# Get all campuses
@router.get("/", response_model=list[CampusResponse])
def read_all_campuses(
    active_only: bool = False,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Non organization admins may only see campuses available to students.
    if current_user.role != Role.ORG_ADMIN:
        active_only = True
    return get_all_campuses(db, active_only=active_only)


# Get one campus by ID
@router.get("/{campus_id:int}", response_model=CampusResponse)
def read_campus(
    campus_id: int,
    db: Session = Depends(get_db),
    _user=Depends(get_current_user),
):
    campus = get_campus_by_id(db, campus_id)

    if campus is None:
        raise HTTPException(status_code=404, detail="Campus not found")

    return campus


# Update an existing campus
@router.put("/{campus_id:int}", response_model=CampusResponse)
def update_existing_campus(
    campus_id: int,
    campus_data: CampusUpdate,
    db: Session = Depends(get_db),
    _admin=Depends(require_org_admin),
):
    campus = get_campus_by_id(db, campus_id)

    if campus is None:
        raise HTTPException(status_code=404, detail="Campus not found")

    update_data = campus_data.model_dump(exclude_unset=True)

    return update_campus(db, campus, update_data)


@router.post("/requests", status_code=201)
def submit_campus_request(
    data: CampusRequestCreate,
    db: Session = Depends(get_db),
    student=Depends(get_current_user),
):
    if student.role != Role.STUDENT:
        raise HTTPException(status_code=403, detail="Only students can request a campus")
    name = " ".join(data.campus_name.split())
    if db.query(Campus).filter(func.lower(Campus.name) == name.lower(), Campus.is_active.is_(True)).first():
        raise HTTPException(status_code=409, detail="This campus is already available. Select it from the campus list.")
    pending = db.query(CampusRequest).filter(
        CampusRequest.student_id == student.id,
        func.lower(CampusRequest.campus_name) == name.lower(),
        CampusRequest.status == "pending",
    ).first()
    if pending:
        raise HTTPException(status_code=409, detail="You already sent this campus request.")
    organization = " ".join(data.organization.split()) if data.organization else None
    requester_name = " ".join(data.student_name.split())
    request = CampusRequest(student_id=student.id, student_name=requester_name, campus_name=name, organization=organization)
    db.add(request)
    db.commit()
    db.refresh(request)
    return {"id": request.id, "campus_name": request.campus_name, "organization": request.organization, "status": request.status}


@router.get("/requests/mine")
def list_my_campus_requests(
    db: Session = Depends(get_db),
    student=Depends(get_current_user),
):
    if student.role != Role.STUDENT:
        raise HTTPException(status_code=403, detail="Only students can view their campus requests")
    return db.query(CampusRequest).filter(
        CampusRequest.student_id == student.id,
    ).order_by(CampusRequest.created_at.desc(), CampusRequest.id.desc()).all()


@router.get("/requests", response_model=list[CampusRequestResponse])
def list_campus_requests(
    db: Session = Depends(get_db),
    _admin=Depends(require_org_admin),
):
    rows = (
        db.query(CampusRequest, User.name)
        .join(User, User.id == CampusRequest.student_id)
        .filter(CampusRequest.status == "pending")
        .order_by(CampusRequest.created_at.asc(), CampusRequest.id.asc())
        .all()
    )
    return [{
        "id": request.id,
        "student_id": request.student_id,
        "student_name": request.student_name or student_name,
        "campus_name": request.campus_name,
        "organization": request.organization,
        "status": request.status,
        "created_at": request.created_at,
    } for request, student_name in rows]


@router.post("/requests/{request_id}/approve", response_model=CampusResponse)
def approve_campus_request(
    request_id: int,
    db: Session = Depends(get_db),
    _admin=Depends(require_org_admin),
):
    request = db.query(CampusRequest).filter(
        CampusRequest.id == request_id,
        CampusRequest.status == "pending",
    ).with_for_update().first()
    if request is None:
        raise HTTPException(status_code=404, detail="Pending campus request not found")
    campus = db.query(Campus).filter(func.lower(Campus.name) == request.campus_name.lower()).first()
    if campus:
        campus.is_active = True
    else:
        campus = Campus(name=request.campus_name, organization=request.organization, is_active=True)
        db.add(campus)
    if request.organization and not campus.organization:
        campus.organization = request.organization
    request.status = "approved"
    db.commit()
    db.refresh(campus)
    return campus
