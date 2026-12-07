"""Member 2 ke tests ke liye self-contained fixtures (in-memory SQLite + fake logged-in user).
Member 1 ka conftest.py ready hone par chaaho to isse uske fixtures se replace kar sakte ho."""
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_user, get_db
from app.api.routes.issues import router as issues_router
from app.core.constants import Role
from app.db.database import Base
import app.models.campus  # noqa: F401  (metadata mein FK targets chahiye)
import app.models.user  # noqa: F401
from app.models.category import Category
import app.models.issue  # noqa: F401
import app.models.status_history  # noqa: F401


@pytest.fixture()
def db():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False)()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture()
def acting():
    """acting(user_id, role, campus_id) se current logged-in user badlo."""
    holder = {"user": SimpleNamespace(id=1, role=Role.STUDENT, campus_id=1, is_active=True)}

    def _set(user_id=1, role=Role.STUDENT, campus_id=1):
        holder["user"] = SimpleNamespace(id=user_id, role=role, campus_id=campus_id, is_active=True)

    _set.holder = holder
    return _set


@pytest.fixture()
def client(db, acting):
    app = FastAPI()
    app.include_router(issues_router)
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: acting.holder["user"]
    return TestClient(app)


@pytest.fixture()
def category(db):
    cat = Category(name="Hostel", description="Hostel issues")
    db.add(cat)
    db.commit()
    return cat


def issue_payload(category_id, **overrides):
    data = {
        "title": "Water cooler broken",
        "description": "The water cooler on floor 2 is not working since Monday.",
        "category_id": category_id,
    }
    data.update(overrides)
    return data
