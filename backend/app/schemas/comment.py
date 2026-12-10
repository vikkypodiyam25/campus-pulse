from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

# Student comment submit karega
class CommentCreate(BaseModel):
    body: str = Field(
        min_length=1,
        max_length=2000,
        description="Comment text"
    )


class CommentUpdate(BaseModel):
    body: str = Field(
        min_length=1,
        max_length=2000,
        description="Updated comment text",
    )

# API comment return karegi
class CommentResponse(BaseModel):
    id: int
    issue_id: int
    user_id: int
    body: str
    author_role: str | None = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)
