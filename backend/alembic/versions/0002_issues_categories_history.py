"""categories, issues, status_history

NOTE: `down_revision` ko Member 1 ki users/campuses wali migration ke revision id par set karo.
"""
import sqlalchemy as sa
from alembic import op

revision = "0002_issues"
down_revision = "36d643154208"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("categories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False, unique=True),
        sa.Column("description", sa.String(255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "issues",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(150), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category_id", sa.Integer(), sa.ForeignKey("categories.id"), nullable=False),
        sa.Column("campus_id", sa.Integer(), sa.ForeignKey("campuses.id"), nullable=False),
        sa.Column("creator_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="open"),
        sa.Column("priority", sa.String(20), nullable=False, server_default="low"),
        sa.Column("is_anonymous", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('open','in_progress','resolved','closed')", name="ck_issues_status"),
        sa.CheckConstraint("priority IN ('low','medium','high','critical')", name="ck_issues_priority"),
    )
    for col in ("category_id", "campus_id", "creator_id", "status", "priority"):
        op.create_index(f"ix_issues_{col}", "issues", [col])

    op.create_table(
        "status_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("issue_id", sa.Integer(), sa.ForeignKey("issues.id", ondelete="CASCADE"), nullable=False),
        sa.Column("old_status", sa.String(20), nullable=True),
        sa.Column("new_status", sa.String(20), nullable=False),
        sa.Column("changed_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_status_history_issue_id", "status_history", ["issue_id"])

    op.create_table("comments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("issue_id", sa.Integer(), sa.ForeignKey("issues.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_comments_id", "comments", ["id"])
    op.create_index("ix_comments_issue_id", "comments", ["issue_id"])
    op.create_index("ix_comments_user_id", "comments", ["user_id"])

    op.create_table("upvotes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("issue_id", sa.Integer(), sa.ForeignKey("issues.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "issue_id", name="uq_user_issue_upvote"),
    )
    op.create_index("ix_upvotes_id", "upvotes", ["id"])

    op.create_table("abuse_reports",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("reporter_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("issue_id", sa.Integer(), sa.ForeignKey("issues.id", ondelete="CASCADE"), nullable=True),
        sa.Column("comment_id", sa.Integer(), sa.ForeignKey("comments.id", ondelete="CASCADE"), nullable=True),
        sa.Column("reason", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("(issue_id IS NOT NULL AND comment_id IS NULL) OR (issue_id IS NULL AND comment_id IS NOT NULL)", name="ck_abuse_report_one_target"),
    )
    for col in ("reporter_id", "issue_id", "comment_id", "status"):
        op.create_index(f"ix_abuse_reports_{col}", "abuse_reports", [col])

    op.create_table("moderation",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("report_id", sa.Integer(), sa.ForeignKey("abuse_reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
    )
    op.create_index("ix_moderation_id", "moderation", ["id"])

    op.create_table("reveal_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("issue_id", sa.Integer(), sa.ForeignKey("issues.id", ondelete="CASCADE"), nullable=False),
        sa.Column("revealed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
    )
    op.create_index("ix_reveal_logs_id", "reveal_logs", ["id"])


def downgrade() -> None:
    op.drop_index("ix_reveal_logs_id", table_name="reveal_logs")
    op.drop_table("reveal_logs")
    op.drop_index("ix_moderation_id", table_name="moderation")
    op.drop_table("moderation")
    for col in ("status", "comment_id", "issue_id", "reporter_id"):
        op.drop_index(f"ix_abuse_reports_{col}", table_name="abuse_reports")
    op.drop_table("abuse_reports")
    op.drop_index("ix_upvotes_id", table_name="upvotes")
    op.drop_table("upvotes")
    for col in ("user_id", "issue_id", "id"):
        op.drop_index(f"ix_comments_{col}", table_name="comments")
    op.drop_table("comments")
    op.drop_index("ix_status_history_issue_id", table_name="status_history")
    op.drop_table("status_history")
    for col in ("priority", "status", "creator_id", "campus_id", "category_id"):
        op.drop_index(f"ix_issues_{col}", table_name="issues")
    op.drop_table("issues")
    op.drop_table("categories")
