import pytest

from app.api.dependencies import get_current_user
from app.models.campus import Campus
from app.models.category import Category
from app.models.issue import Issue
from app.models.user import User


@pytest.fixture
def comment_user(db):
    campus = Campus(name="Comment Campus", organization="Test Org")
    db.add(campus)
    db.flush()
    user = User(
        name="Comment Student",
        email="comment@example.com",
        password_hash="hashed",
        role="student",
        campus_id=campus.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def comment_issue(db, comment_user):
    category = Category(name="Comment Test Category")
    db.add(category)
    db.flush()
    issue = Issue(
        id=201,
        title="Comment test issue",
        description="Issue used for comment tests",
        category_id=category.id,
        campus_id=comment_user.campus_id,
        creator_id=comment_user.id,
    )
    db.add(issue)
    db.commit()
    db.refresh(issue)
    return issue.id


def authenticate(app, user):
    app.dependency_overrides[get_current_user] = lambda: user


def test_create_list_and_count_comments(client, db, comment_user, comment_issue):
    authenticate(client.app, comment_user)

    created = client.post(
        f"/api/issues/{comment_issue}/comments",
        json={"body": "  A useful comment  "},
    )
    assert created.status_code == 201
    assert created.json()["body"] == "A useful comment"

    listed = client.get(f"/api/issues/{comment_issue}/comments")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    counted = client.get(f"/api/issues/{comment_issue}/comments/count")
    assert counted.status_code == 200
    assert counted.json()["total_comments"] == 1


def test_invalid_comment_body(client, comment_user, comment_issue):
    authenticate(client.app, comment_user)
    response = client.post(
        f"/api/issues/{comment_issue}/comments",
        json={"body": "   "},
    )
    assert response.status_code == 422


def test_comment_invalid_issue(client, comment_user):
    authenticate(client.app, comment_user)
    response = client.post(
        "/api/issues/99998/comments",
        json={"body": "Valid comment"},
    )
    assert response.status_code == 404


def test_comment_requires_authentication(client, comment_issue):
    response = client.post(
        f"/api/issues/{comment_issue}/comments",
        json={"body": "Valid comment"},
    )
    assert response.status_code == 401
