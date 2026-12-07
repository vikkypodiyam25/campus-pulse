from sqlalchemy import Column, Integer, String, Text
from app.db.database import Base

class Moderation(Base):
    __tablename__ = "moderation"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, nullable=False)
    actor_id = Column(Integer, nullable=False)
    action = Column(String, nullable=False)
    reason = Column(Text, nullable=True)
