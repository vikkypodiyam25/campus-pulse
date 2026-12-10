"""Store the student-provided name on campus requests."""

from alembic import op
import sqlalchemy as sa


revision = "0007_campus_request_name"
down_revision = "0006_campus_request_org"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("campus_requests", sa.Column("student_name", sa.String(length=100), nullable=True))


def downgrade() -> None:
    op.drop_column("campus_requests", "student_name")
