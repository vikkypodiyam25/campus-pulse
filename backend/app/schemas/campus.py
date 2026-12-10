

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class CampusCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    organization: str | None = None


class CampusResponse(BaseModel):
    id: int
    name: str
    organization: str | None = None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class CampusUpdate(BaseModel):
    # Both fields are optional
    name: str | None = Field(default=None, min_length=2, max_length=100)
    organization: str | None = None
    is_active: bool | None = None


class CampusRequestCreate(BaseModel):
    student_name: str = Field(min_length=2, max_length=100)
    campus_name: str = Field(min_length=2, max_length=150)
    organization: str | None = Field(default=None, max_length=150)


class CampusRequestResponse(BaseModel):
    id: int
    student_id: int
    student_name: str
    campus_name: str
    organization: str | None = None
    status: str
    created_at: datetime
