
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CampusAssignment(BaseModel):
    """A student may choose one active campus for their account."""

    campus_id: int = Field(gt=0)

    model_config = ConfigDict(extra="forbid")


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    campus_id: int | None = None
    is_active: bool
    login_count: int = 0
    last_login_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class UserUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    email: EmailStr | None = None 
    role: str | None = Field(default=None, pattern="^(student|campus_admin|org_admin)$")
    campus_id: int | None = Field(default=None, gt=0)
    is_active: bool | None = None

    model_config = ConfigDict(extra="forbid")
