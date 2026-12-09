"""Allow private, unassigned issue drafts and seed starter categories."""

from alembic import op
import sqlalchemy as sa


revision = "0003_private_drafts"
down_revision = "0002_issues"
branch_labels = None
depends_on = None


STARTER_CATEGORIES = (
    ("Facilities", "Buildings, classrooms, equipment, and shared spaces."),
    ("Hostel", "Hostel rooms and common areas."),
    ("Food & Dining", "Dining hall and food service."),
    ("Safety", "Safety concerns and urgent hazards."),
    ("Other", "Campus concerns that do not fit another category."),
)


def upgrade() -> None:
    op.alter_column(
        "issues",
        "campus_id",
        existing_type=sa.Integer(),
        existing_nullable=False,
        nullable=True,
    )

    bind = op.get_bind()
    for name, description in STARTER_CATEGORIES:
        exists = bind.execute(
            sa.text("SELECT id FROM categories WHERE name = :name"),
            {"name": name},
        ).first()
        if exists is None:
            bind.execute(
                sa.text(
                    "INSERT INTO categories (name, description, is_active) "
                    "VALUES (:name, :description, TRUE)"
                ),
                {"name": name, "description": description},
            )


def downgrade() -> None:
    bind = op.get_bind()
    unassigned = bind.execute(
        sa.text("SELECT COUNT(*) FROM issues WHERE campus_id IS NULL")
    ).scalar_one()
    if unassigned:
        raise RuntimeError("Cannot downgrade while private issue drafts exist")

    names = tuple(name for name, _ in STARTER_CATEGORIES)
    bind.execute(
        sa.text(
            "DELETE FROM categories WHERE name IN :names "
            "AND id NOT IN (SELECT category_id FROM issues)"
        ).bindparams(sa.bindparam("names", expanding=True)),
        {"names": names},
    )
    op.alter_column(
        "issues",
        "campus_id",
        existing_type=sa.Integer(),
        existing_nullable=True,
        nullable=False,
    )
