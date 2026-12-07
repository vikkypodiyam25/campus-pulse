from sqlalchemy import Column, Integer, String, text
from app.db.base_class import Base

class Moderation(Base):
    __tablename__ = "moderation"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, nullable=False)
    admin_id = Column(Integer, nullable=False)
    reason = Column(text, nullable=True)