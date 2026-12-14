from datetime import datetime
from sqlalchemy import (Integer, String, Text, ForeignKey, DateTime, CheckConstraint, UniqueConstraint, func)
from sqlalchemy.orm import Mapped, mapped_column
from app.db.database import Base
from app.core.constants import ReportStatus

class AbuseReport(Base):
    __tablename__ = "abuse_reports"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    reporter_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    issue_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("issues.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    comment_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("comments.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    reason: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default=ReportStatus.PENDING,
        nullable=False,
        index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    __table_args__ = (
        UniqueConstraint("reporter_id", "issue_id", name="uq_reporter_issue_abuse"),
        UniqueConstraint("reporter_id", "comment_id", name="uq_reporter_comment_abuse"),
        CheckConstraint(
            """
            (issue_id IS NOT NULL AND comment_id IS NULL)
            OR
            (issue_id IS NULL AND comment_id IS NOT NULL)
            """,
            name="ck_abuse_report_one_target"
        ),
    )
