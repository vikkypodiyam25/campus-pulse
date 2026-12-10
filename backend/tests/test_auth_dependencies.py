import pytest
from fastapi import HTTPException

from app.api.dependencies import get_current_user
from app.core.security import create_access_token
from app.models.user import User


def test_current_user_reads_role_from_database(db):
    user = User(
        name="Student",
        email="student@example.com",
        password_hash="unused-in-this-test",
        role="student",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Even if a token carries a different role claim, authorization uses the
    # current database record, not a role supplied by the token/client.
    current_user = get_current_user(
        create_access_token({"sub": str(user.id), "role": "org_admin"}), db
    )

    assert current_user.id == user.id
    assert current_user.role == "student"


def test_disabled_user_cannot_use_existing_token(db):
    user = User(
        name="Disabled account",
        email="disabled@example.com",
        password_hash="unused-in-this-test",
        role="org_admin",
        is_active=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    with pytest.raises(HTTPException) as error:
        get_current_user(create_access_token({"sub": str(user.id)}), db)

    assert error.value.status_code == 401


def test_expired_token_is_rejected(db):
    from datetime import datetime, timedelta, timezone

    from jose import jwt

    from app.core.config import settings

    token = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )

    with pytest.raises(HTTPException) as error:
        get_current_user(token, db)

    assert error.value.status_code == 401
