from sqlalchemy import Column, Integer, Text, ForeignKey
from app.db.database import Base

class RevealLog(Base):
    __tablename__ = "reveal_logs"

    id = Column(Integer, primary_key=True, index=True)
    issue_id = Column(Integer, ForeignKey("issues.id", ondelete="CASCADE"), nullable=False)
    revealed_by_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    reason = Column(Text, nullable=True)
