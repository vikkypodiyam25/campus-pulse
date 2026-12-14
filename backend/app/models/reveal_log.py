from sqlalchemy import Column, Integer, Text, ForeignKey, DateTime
from app.db.database import Base
from app.utils.time_utils import utcnow

class RevealLog(Base):
    __tablename__ = "reveal_logs"

    id = Column(Integer, primary_key=True, index=True)
    issue_id = Column(Integer, ForeignKey("issues.id", ondelete="CASCADE"), nullable=False)
    revealed_by_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
