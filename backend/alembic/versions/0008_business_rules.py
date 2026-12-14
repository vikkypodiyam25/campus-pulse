"""Align issue lifecycle, moderation, and response metadata with business rules."""
from alembic import op
import sqlalchemy as sa

revision = "0008_business_rules"
down_revision = "0007_campus_request_name"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("issues") as batch:
        batch.add_column(sa.Column("first_response_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("last_reopened_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("merged_into_id", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("is_hidden", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column("is_removed", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column("is_private", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.drop_constraint("ck_issues_status", type_="check")
        batch.create_check_constraint("ck_issues_status", "status IN ('open','acknowledged','in_progress','resolved','closed','merged')")
        batch.create_foreign_key("fk_issues_merged_into_id_issues", "issues", ["merged_into_id"], ["id"])
        batch.create_index("ix_issues_merged_into_id", ["merged_into_id"])
    with op.batch_alter_table("comments") as batch:
        batch.add_column(sa.Column("is_internal", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column("is_hidden", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.add_column(sa.Column("is_removed", sa.Boolean(), nullable=False, server_default=sa.false()))
    with op.batch_alter_table("abuse_reports") as batch:
        batch.create_unique_constraint("uq_reporter_issue_abuse", ["reporter_id", "issue_id"])
        batch.create_unique_constraint("uq_reporter_comment_abuse", ["reporter_id", "comment_id"])
    with op.batch_alter_table("reveal_logs") as batch:
        batch.add_column(sa.Column("created_at", sa.DateTime(timezone=True), nullable=True))
    with op.batch_alter_table("moderation") as batch:
        batch.add_column(sa.Column("created_at", sa.DateTime(timezone=True), nullable=True))
    bind = op.get_bind()
    categories = [
        ("Facilities", "Buildings, equipment, and shared spaces."),
        ("Hostel", "Hostel rooms and common areas."),
        ("Food & Dining", "Dining and food service."),
        ("Safety", "Safety hazards and security."),
        ("Health & Hygiene", "Health, sanitation, and hygiene."),
        ("Harassment", "Harassment and conduct concerns."),
        ("Other", "Other campus concerns."),
    ]
    for name, description in categories:
        bind.execute(sa.text("INSERT INTO categories (name, description, is_active) SELECT :name, :description, TRUE WHERE NOT EXISTS (SELECT 1 FROM categories WHERE lower(name)=lower(:name))"), {"name": name, "description": description})


def downgrade():
    with op.batch_alter_table("moderation") as batch:
        batch.drop_column("created_at")
    with op.batch_alter_table("reveal_logs") as batch:
        batch.drop_column("created_at")
    with op.batch_alter_table("abuse_reports") as batch:
        batch.drop_constraint("uq_reporter_comment_abuse", type_="unique")
        batch.drop_constraint("uq_reporter_issue_abuse", type_="unique")
    with op.batch_alter_table("comments") as batch:
        batch.drop_column("is_removed")
        batch.drop_column("is_hidden")
        batch.drop_column("is_internal")
    with op.batch_alter_table("issues") as batch:
        batch.drop_index("ix_issues_merged_into_id")
        batch.drop_constraint("fk_issues_merged_into_id_issues", type_="foreignkey")
        batch.drop_constraint("ck_issues_status", type_="check")
        batch.create_check_constraint("ck_issues_status", "status IN ('open','in_progress','resolved','closed','merged')")
        for column in ("is_private", "is_removed", "is_hidden", "merged_into_id", "last_reopened_at", "first_response_at"):
            batch.drop_column(column)
