from sqlalchemy import Column, Integer, String, Boolean
from sqlalchemy.orm import relationship

from app.db.database import Base


class Campus(Base):
    __tablename__ = "campuses"

    # Unique ID for every campus
    id = Column(Integer, primary_key=True, index=True)

    # Campus information
    name = Column(String(150), nullable=False)
    organization = Column(String(150), nullable=True)

    # Check whether campus is active
    is_active = Column(Boolean, default=True, nullable=False)

    # One campus can have multiple users
    users = relationship("User", back_populates="campus")
