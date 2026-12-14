from sqlalchemy.orm import Session
from sqlalchemy import func

from app.crud.user import get_user_by_email, create_user
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.utils.time_utils import utcnow


def register_user(db: Session, name: str, email: str, password: str):
    email = email.strip().lower()
    existing_user = get_user_by_email(db, email)

    if existing_user:
        raise ValueError("Email already registered")

    password_hash = hash_password(password)

    user = create_user(
        db=db,
        name=name,
        email=email,
        password_hash=password_hash,
    )

    return user


def login_user(db: Session, email: str, password: str):
    # Email addresses are case-insensitive for account lookup. Keep the
    # password untouched because leading/trailing spaces may be intentional.
    email = email.strip().lower()
    from app.models.user import User

    user = db.query(User).filter(func.lower(User.email) == email).first()

    if not user:
        raise ValueError("Invalid email or password")

    if not user.is_active:
        raise ValueError("Account is inactive")

    if not verify_password(password, user.password_hash):
        raise ValueError("Invalid email or password")
    user.login_count = (user.login_count or 0) + 1
    user.last_login_at = utcnow()
    db.commit()
    token = create_access_token({
        "sub": str(user.id), "role": user.role, "campus_id": user.campus_id,
    })

    return {
        "access_token": token,
        "token_type": "bearer",
    }
