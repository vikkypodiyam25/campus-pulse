import pytest
from sqlalchemy import text

from app.api.dependencies import get_current_user
from app.models.campus import Campus
from app.models.category import Category
from app.models.issue import Issue
from app.models.user import User


@pytest.fixture
def report_student(db):
    campus = Campus(name="Report Campus", organization="Test Org")
    db.add(campus)
    db.flush()
    user = User(
        name="Report Student",
        email="report@example.com",
        password_hash="hashed",
        role="student",
        campus_id=campus.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def report_issue(db, report_student):
    category = Category(name="Report Test Category")
    db.add(category)
    db.flush()
    issue = Issue(
        id=301,
        title="Report test issue",
        description="Issue used for report tests",
        category_id=category.id,
        campus_id=report_student.campus_id,
        creator_id=report_student.id,
    )
    db.add(issue)
    db.commit()
    db.refresh(issue)
    return issue.id


def authenticate(app, user):
    app.dependency_overrides[get_current_user] = lambda: user


def test_submit_issue_report(client, report_student, report_issue):
    authenticate(client.app, report_student)
    response = client.post(
        "/api/reports/",
        json={"issue_id": report_issue, "reason": "spam", "description": "Duplicate post"},
    )
    assert response.status_code == 201
    assert response.json()["status"] == "pending"
    assert response.json()["reporter_id"] == report_student.id


def test_submit_report_requires_valid_target(client, report_student):
    authenticate(client.app, report_student)

    neither = client.post("/api/reports/", json={"reason": "spam"})
    assert neither.status_code == 422

    missing_issue = client.post(
        "/api/reports/",
        json={"issue_id": 99997, "reason": "spam"},
    )
    assert missing_issue.status_code == 404


def test_report_analytics_totals(client, report_student, report_issue):
    authenticate(client.app, report_student)

    client.post(
        "/api/reports/",
        json={"issue_id": report_issue, "reason": "harassment"},
    )

    analytics = client.get("/api/reports/analytics")
    assert analytics.status_code == 200
    assert analytics.json()["total_reports"] == 1
    assert analytics.json()["pending_reports"] == 1


def test_report_requires_authentication(client, report_issue):
    response = client.post(
        "/api/reports/",
        json={"issue_id": report_issue, "reason": "spam"},
    )
    assert response.status_code == 401
