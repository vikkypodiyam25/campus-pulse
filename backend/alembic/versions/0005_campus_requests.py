"""Store student requests for campuses missing from the directory."""

from alembic import op
import sqlalchemy as sa


revision = "0005_campus_requests"
down_revision = "0004_login_activity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "campus_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("student_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("campus_name", sa.String(length=150), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="pending", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_campus_requests_id", "campus_requests", ["id"])
    op.create_index("ix_campus_requests_student_id", "campus_requests", ["student_id"])


def downgrade() -> None:
    op.drop_index("ix_campus_requests_student_id", table_name="campus_requests")
    op.drop_index("ix_campus_requests_id", table_name="campus_requests")
    op.drop_table("campus_requests")
