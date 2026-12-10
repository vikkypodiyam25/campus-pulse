from types import SimpleNamespace

from app.api.dependencies import get_current_user
from app.main import app
from app.models.user import User


def add_user(db, name, email, campus_id):
    user = User(
        name=name,
        email=email,
        password_hash="never-return-this",
        role="student",
        campus_id=campus_id,
        is_active=True,
    )
    db.add(user)
    db.commit()


def test_campus_admin_directory_is_limited_to_own_campus(client, db):
    add_user(db, "Campus one", "one@example.com", 1)
    add_user(db, "Campus two", "two@example.com", 2)
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=3, role="campus_admin", campus_id=1, is_active=True
    )

    response = client.get("/api/users/")

    assert response.status_code == 200
    assert [user["email"] for user in response.json()] == ["one@example.com"]
    assert "password_hash" not in response.json()[0]


def test_student_cannot_read_user_directory(client):
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=2, role="student", campus_id=1, is_active=True
    )

    response = client.get("/api/users/")

    assert response.status_code == 403


def test_org_admin_directory_includes_users_across_campuses(client, db):
    add_user(db, "Campus one", "one@example.com", 1)
    add_user(db, "Campus two", "two@example.com", 2)
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=3, role="org_admin", campus_id=None, is_active=True
    )

    response = client.get("/api/users/")

    assert response.status_code == 200
    assert {user["email"] for user in response.json()} == {
        "one@example.com", "two@example.com"
    }


def test_student_campus_selection_is_saved_and_visible_to_admin(client, db):
    from app.models.campus import Campus

    campus = Campus(name="Dantewada Campus", organization="NavGurukul", is_active=True)
    student = User(
        name="Student", email="student@example.com", password_hash="unused",
        role="student", campus_id=None, is_active=True,
    )
    db.add_all([campus, student])
    db.commit()
    db.refresh(campus)
    db.refresh(student)

    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=student.id, role="student", campus_id=None, is_active=True
    )
    assigned = client.post("/api/users/me/campus", json={"campus_id": campus.id})
    assert assigned.status_code == 200
    assert assigned.json()["campus_id"] == campus.id

    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=99, role="org_admin", campus_id=None, is_active=True
    )
    directory = client.get("/api/users/")
    saved_student = next(user for user in directory.json() if user["id"] == student.id)
    assert saved_student["campus_id"] == campus.id
