from types import SimpleNamespace

import pytest

from app.api.dependencies import get_current_user


@pytest.fixture(autouse=True)
def authenticate_org_admin(client):
    client.app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=1,
        role="org_admin",
        campus_id=None,
        is_active=True,
    )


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
