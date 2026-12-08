from logging.config import fileConfig

from sqlalchemy import create_engine, pool
from alembic import context

# Import database settings
from app.core.config import settings

# Import SQLAlchemy Base
from app.db.database import Base

# Import models so Alembic can detect their tables
from app.models import User, Campus
from app.models.category import Category
from app.models.issue import Issue
from app.models.status_history import StatusHistory
from app.models.upvote import Upvote
from app.models.comment import Comment
from app.models.abuse_report import AbuseReport
from app.models.moderation import Moderation
from app.models.reveal_log import RevealLog


# Alembic configuration
config = context.config

# Connect SQLAlchemy models metadata
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations without creating a database connection."""

    context.configure(
        url=settings.DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations using a live database connection."""

    connectable = create_engine(
        settings.DATABASE_URL,
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()

    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
