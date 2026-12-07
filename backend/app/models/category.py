from sqlalchemy import Boolean, Column, DateTime, Integer, String

from app.db.database import Base
from app.utils.time_utils import utcnow


class Category(Base):
    """Selectable issue category (e.g. Hostel, Mess, Safety)."""

    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), nullable=False, unique=True)
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
