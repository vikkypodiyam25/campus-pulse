"""Store organization submitted with campus requests."""

from alembic import op
import sqlalchemy as sa


revision = "0006_campus_request_org"
down_revision = "0005_campus_requests"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("campus_requests", sa.Column("organization", sa.String(length=150), nullable=True))


def downgrade() -> None:
    op.drop_column("campus_requests", "organization")
