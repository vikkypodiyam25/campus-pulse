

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