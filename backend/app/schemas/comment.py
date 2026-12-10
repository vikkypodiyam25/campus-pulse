from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=2000, description="Comment text")

    @field_validator("body")
    @classmethod
    def validate_body(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Comment body cannot be empty")
        return value


class CommentUpdate(BaseModel):
    body: str = Field(min_length=1, max_length=2000, description="Updated comment text")

    @field_validator("body")
    @classmethod
    def validate_body(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Comment body cannot be empty")
        return value


class CommentResponse(BaseModel):
    id: int
    issue_id: int
    user_id: int
    body: str
    author_role: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
