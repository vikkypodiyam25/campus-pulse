from sqlalchemy import (
    Boolean, CheckConstraint, Column, DateTime, ForeignKey, Integer, String, Text,
)
from sqlalchemy.orm import relationship

from app.core.constants import IssueStatus, Priority
from app.db.database import Base
from app.utils.time_utils import utcnow


def _in(column: str, values) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Issue(Base):
    """Ek campus issue. status/priority/creator/campus server decide karta hai."""

    __tablename__ = "issues"
    __table_args__ = (
        CheckConstraint(_in("status", IssueStatus.ALL), name="ck_issues_status"),
        CheckConstraint(_in("priority", Priority.ALL), name="ck_issues_priority"),
    )

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False, index=True)
    # None means the creator has saved this report privately before choosing a campus.
    campus_id = Column(Integer, ForeignKey("campuses.id"), nullable=True, index=True)
    creator_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    status = Column(String(20), nullable=False, default=IssueStatus.OPEN, index=True)
    priority = Column(String(20), nullable=False, default=Priority.LOW, index=True)
    is_anonymous = Column(Boolean, nullable=False, default=False)
    is_private = Column(Boolean, nullable=False, default=False, server_default="0")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    closed_at = Column(DateTime(timezone=True), nullable=True)
    first_response_at = Column(DateTime(timezone=True), nullable=True)
    last_reopened_at = Column(DateTime(timezone=True), nullable=True)
    merged_into_id = Column(Integer, ForeignKey("issues.id"), nullable=True, index=True)
    is_hidden = Column(Boolean, nullable=False, default=False, server_default="0")
    is_removed = Column(Boolean, nullable=False, default=False, server_default="0")

    category = relationship("Category")
    status_history = relationship(
        "StatusHistory",
        back_populates="issue",
        order_by="StatusHistory.id",
        cascade="all, delete-orphan",
    )
