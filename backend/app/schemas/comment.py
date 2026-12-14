from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator

# Student comment submit karega
class CommentCreate(BaseModel):
    body: str = Field(
        min_length=1,
        max_length=1000,
        description="Comment text"
    )
    is_internal: bool = False

    @field_validator("body")
    @classmethod
    def strip_body(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("comment cannot be blank")
        return value


class CommentUpdate(BaseModel):
    body: str = Field(
        min_length=1,
        max_length=1000,
        description="Updated comment text",
    )

    @field_validator("body")
    @classmethod
    def strip_body(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("comment cannot be blank")
        return value

# API comment return karegi
class CommentResponse(BaseModel):
    id: int
    issue_id: int
    user_id: int | None = None
    body: str
    author_role: str | None = None
    is_internal: bool = False
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)
