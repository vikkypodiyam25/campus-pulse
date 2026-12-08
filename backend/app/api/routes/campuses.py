

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.dependencies import get_current_user
from app.core.constants import Role

from app.db.database import get_db
from app.schemas.campus import CampusCreate, CampusUpdate, CampusResponse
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
def read_all_campuses(db: Session = Depends(get_db), _user=Depends(get_current_user)):
    return get_all_campuses(db)


# Get one campus by ID
@router.get("/{campus_id}", response_model=CampusResponse)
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
@router.put("/{campus_id}", response_model=CampusResponse)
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
