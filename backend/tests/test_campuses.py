
def test_create_campus(client):
    response = client.post(
        "/api/campuses/",
        json={
            "name": "Test Campus",
            "organization": "NavGurukul"
        }
    )

    assert response.status_code == 201

    data = response.json()
    assert data["name"] == "Test Campus"
    assert data["organization"] == "NavGurukul"


def test_get_all_campuses(client):
    response = client.get("/api/campuses/")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_campus_by_id(client):
    create_response = client.post(
        "/api/campuses/",
        json={
            "name": "Bastar Campus",
            "organization": "NavGurukul"
        }
    )

    assert create_response.status_code == 201

    campus_id = create_response.json()["id"]

    response = client.get(f"/api/campuses/{campus_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Bastar Campus"


def test_update_campus(client):
    create_response = client.post(
        "/api/campuses/",
        json={
            "name": "Old Campus",
            "organization": "Old Organization"
        }
    )

    assert create_response.status_code == 201

    campus_id = create_response.json()["id"]

    response = client.put(
        f"/api/campuses/{campus_id}",
        json={
            "name": "Updated Campus",
            "organization": "NavGurukul"
        }
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Campus"
    assert response.json()["organization"] == "NavGurukul"


def test_get_campus_not_found(client):
    response = client.get("/api/campuses/99999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Campus not found"


def test_active_campus_filter_hides_inactive_campuses(client, db):
    from app.models.campus import Campus

    db.add_all([
        Campus(name="Active campus", is_active=True),
        Campus(name="Old campus", is_active=False),
    ])
    db.commit()

    response = client.get("/api/campuses/?active_only=true")

    assert response.status_code == 200
    assert [campus["name"] for campus in response.json()] == ["Active campus"]


def test_org_admin_can_deactivate_a_campus(client):
    campus_id = client.post("/api/campuses/", json={"name": "Old campus"}).json()["id"]

    response = client.put(f"/api/campuses/{campus_id}", json={"is_active": False})

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_student_can_request_campus_and_org_admin_can_add_it(client, db):
    from types import SimpleNamespace
    from app.api.dependencies import get_current_user
    from app.main import app

    from app.models.user import User
    student_user = User(name="Student Requester", email="requester@example.com", password_hash="unused", role="student", is_active=True)
    db.add(student_user)
    db.commit()
    db.refresh(student_user)
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=student_user.id, role="student", campus_id=None, is_active=True
    )
    requested = client.post("/api/campuses/requests", json={
        "student_name": "  Student Requester  ",
        "campus_name": "  My New Campus  ", "organization": "  Campus Foundation  "
    })
    assert requested.status_code == 201
    assert requested.json()["campus_name"] == "My New Campus"
    assert requested.json()["organization"] == "Campus Foundation"

    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=1, role="org_admin", campus_id=None, is_active=True
    )
    queue = client.get("/api/campuses/requests")
    assert queue.status_code == 200
    assert queue.json()[0]["campus_name"] == "My New Campus"
    assert queue.json()[0]["student_name"] == "Student Requester"
    assert queue.json()[0]["organization"] == "Campus Foundation"

    approved = client.post(f"/api/campuses/requests/{requested.json()['id']}/approve")
    assert approved.status_code == 200
    assert approved.json()["name"] == "My New Campus"
    assert approved.json()["organization"] == "Campus Foundation"
    assert approved.json()["is_active"] is True
