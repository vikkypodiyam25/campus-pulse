from sqlalchemy.orm import Session

from app.models.campus import Campus


def get_campus_by_id(db: Session, campus_id: int):
    return db.query(Campus).filter(Campus.id == campus_id).first()


def get_all_campuses(db: Session, active_only: bool = False):
    query = db.query(Campus)
    if active_only:
        query = query.filter(Campus.is_active.is_(True))
    return query.order_by(Campus.name.asc(), Campus.id.asc()).all()


def create_campus(
    db: Session,
    name: str,
    organization: str | None = None,
):
    campus = Campus(
        name=name,
        organization=organization,
    )

    db.add(campus)
    db.commit()
    db.refresh(campus)

    return campus
def update_campus(db: Session, campus: Campus, update_data: dict):
    # Update only the fields provided
    for key, value in update_data.items():
        setattr(campus, key, value)

    # Save changes in PostgreSQL
    db.commit()

    # Get the latest updated campus data
    db.refresh(campus)

    return campus

