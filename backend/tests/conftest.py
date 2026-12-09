import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.api.dependencies import get_current_user
from app.db.database import Base, get_db
from app.main import app
from app.core.config import settings

# Import all model modules so Base.metadata contains every table.
from app.models import user, campus, upvote, comment, abuse_report, issue, category


TEST_DATABASE_URL = settings.DATABASE_URL.replace(
    "/campus_pulse",
    "/campus_pulse_test"
)

# Create the test database when it does not exist yet.
maintenance_url = settings.DATABASE_URL.rsplit("/", 1)[0] + "/postgres"
maintenance_engine = create_engine(maintenance_url, isolation_level="AUTOCOMMIT")
with maintenance_engine.connect() as maintenance_connection:
    database_exists = maintenance_connection.execute(
        text("SELECT 1 FROM pg_database WHERE datname = 'campus_pulse_test'")
    ).scalar()
    if not database_exists:
        maintenance_connection.execute(text("CREATE DATABASE campus_pulse_test"))
maintenance_engine.dispose()

test_engine = create_engine(TEST_DATABASE_URL)

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False
)


@pytest.fixture
def db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    database = TestingSessionLocal()
    try:
        yield database
    finally:
        database.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
