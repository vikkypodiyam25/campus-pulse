from logging.config import fileConfig

from sqlalchemy import create_engine, pool
from alembic import context

# Import database settings
from app.core.config import settings

# Import SQLAlchemy Base
from app.db.database import Base

# Import models so Alembic can detect their tables
from app.models import (
    AbuseReport,
    Campus,
    Category,
    Comment,
    Issue,
    Moderation,
    RevealLog,
    StatusHistory,
    Upvote,
    User,
)


# Alembic configuration
config = context.config

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.

fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = settings.DATABASE_URL
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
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


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
