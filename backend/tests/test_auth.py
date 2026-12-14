from app.core.security import hash_password
from app.models.user import User


def test_login_normalizes_email_case_and_whitespace(client, db):
    db.add(User(
        name="Vikky Kumar",
        email="vikkykumar@gmail.com",
        password_hash=hash_password("test-password-123"),
        role="student",
        is_active=True,
    ))
    db.commit()

    response = client.post("/api/auth/login", json={
        "email": "  VIKKYKUMAR@GMAIL.COM  ",
        "password": "test-password-123",
    })

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_swagger_token_endpoint_accepts_email_as_username(client, db):
    db.add(User(
        name="Student",
        email="student@example.com",
        password_hash=hash_password("test-password-123"),
        role="student",
        is_active=True,
    ))
    db.commit()

    response = client.post("/api/auth/token", data={
        "username": "STUDENT@example.com",
        "password": "test-password-123",
    })

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


