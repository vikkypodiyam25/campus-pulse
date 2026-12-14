
from fastapi import APIRouter, Depends, Form, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from typing import Annotated
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse
from app.schemas.user import UserResponse
from app.services.auth_service import register_user, login_user


router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class EmailPasswordForm(OAuth2PasswordRequestForm):
    """OAuth2 form that documents username as the email used by this app."""


# Register a new user
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    try:
        user = register_user(
            db=db,
            name=data.name,
            email=data.email,
            password=data.password
        )
        return user
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# JSON login endpoint (useful for frontend)
@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    try:
        return login_user(
            db=db,
            email=data.email,
            password=data.password
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )


# Form login endpoint (used by Swagger OAuth2 Authorize)
@router.post("/token", response_model=TokenResponse)
def login_for_swagger(
    form_data: Annotated[
        EmailPasswordForm,
        Depends(EmailPasswordForm),
    ],
    db: Session = Depends(get_db)
):
    try:
        return login_user(
            db=db,
            email=form_data.username,
            password=form_data.password
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
