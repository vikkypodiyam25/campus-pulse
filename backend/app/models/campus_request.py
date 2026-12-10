from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db.database import Base
from app.utils.time_utils import utcnow


class CampusRequest(Base):
    __tablename__ = "campus_requests"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    student_name = Column(String(100), nullable=True)
    campus_name = Column(String(150), nullable=False)
    organization = Column(String(150), nullable=True)
    status = Column(String(20), nullable=False, default="pending", server_default="pending")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    student = relationship("User")
