import pytest
from sqlalchemy import text

from app.api.dependencies import get_current_user
from app.models.campus import Campus
from app.models.user import User


@pytest.fixture
def upvote_user(db):
    campus = Campus(name="Upvote Campus", organization="Test Org")
    db.add(campus)
    db.flush()
    user = User(
        name="Upvote Student",
        email="upvote@example.com",
        password_hash="hashed",
        role="student",
        campus_id=campus.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def issue(db):
    db.execute(text("INSERT INTO issues (id) VALUES (101) ON CONFLICT (id) DO NOTHING"))
    db.commit()
    return 101


def authenticate(app, user):
    app.dependency_overrides[get_current_user] = lambda: user


def test_upvote_duplicate_unvote_and_count(client, db, upvote_user, issue):
    authenticate(client.app, upvote_user)

    first = client.post(f"/api/issues/{issue}/upvote")
    assert first.status_code == 201

    duplicate = client.post(f"/api/issues/{issue}/upvote")
    assert duplicate.status_code == 409

    state = client.get(f"/api/issues/{issue}/upvote")
    assert state.status_code == 200
    assert state.json()["has_upvoted"] is True
    assert state.json()["total_upvotes"] == 1

    removed = client.delete(f"/api/issues/{issue}/upvote")
    assert removed.status_code == 200

    state = client.get(f"/api/issues/{issue}/upvote")
    assert state.json()["has_upvoted"] is False
    assert state.json()["total_upvotes"] == 0


def test_upvote_invalid_issue(client, upvote_user):
    authenticate(client.app, upvote_user)
    response = client.post("/api/issues/99999/upvote")
    assert response.status_code == 404


def test_upvote_requires_authentication(client, issue):
    response = client.post(f"/api/issues/{issue}/upvote")
    assert response.status_code == 401
