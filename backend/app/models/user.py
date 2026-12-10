from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship

from app.db.database import Base


class User(Base):
    __tablename__ = "users"

    # Unique ID for every user
    id = Column(Integer, primary_key=True, index=True)

    # User's personal information
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)

    # Store hashed password, never plain password
    password_hash = Column(String(255), nullable=False)

    # User role: student, campus_admin, org_admin
    role = Column(String(50), nullable=False, default="student")

    # Link user to their campus
    campus_id = Column(Integer, ForeignKey("campuses.id"), nullable=True)

    # Check whether account is active
    is_active = Column(Boolean, default=True, nullable=False)
    login_count = Column(Integer, default=0, nullable=False, server_default="0")
    last_login_at = Column(DateTime(timezone=True), nullable=True)

    # Relationship with Campus model
    campus = relationship("Campus", back_populates="users")

