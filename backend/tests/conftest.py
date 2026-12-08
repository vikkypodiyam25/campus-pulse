import pytest
from sqlalchemy import Column, Integer, Table, create_engine, text
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.main import app
from app.db.database import Base, get_db
from app.models import user, campus
from app.core.config import settings


TEST_DATABASE_URL = settings.DATABASE_URL.replace(
    "/campus_pulse",
    "/campus_pulse_test"
)

test_engine = create_engine(TEST_DATABASE_URL)

Table("issues", Base.metadata, Column("id", Integer, primary_key=True))

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False
)


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    with test_engine.begin() as connection:
        connection.execute(text("CREATE TABLE IF NOT EXISTS issues (id INTEGER PRIMARY KEY)"))

    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)
    with test_engine.begin() as connection:
        dialect = test_engine.dialect.name
        if dialect == "sqlite":
            connection.execute(text("DROP TABLE IF EXISTS issues"))
        else:
            connection.execute(text("DROP TABLE IF EXISTS issues CASCADE"))


@pytest.fixture
def db():
    database = TestingSessionLocal()
    try:
        yield database
    finally:
        database.rollback()
        for table in reversed(Base.metadata.sorted_tables):
            if table.name != "issues":
                database.execute(table.delete())
        database.execute(text("DELETE FROM issues"))
        database.commit()
        database.close()


@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()