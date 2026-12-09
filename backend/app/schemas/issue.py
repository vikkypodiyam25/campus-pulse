from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.constants import IssueStatus, Priority


# ---------- Category ----------
class CategoryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=80)
    description: Optional[str] = Field(default=None, max_length=255)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("name too short")
        return v


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
    is_active: bool


# ---------- Issue input ----------
# Client sirf yeh fields bhej sakta hai. owner/campus/status/priority server set karta hai;
# extra="forbid" se protected field bhejne par 422 milta hai.
class IssueCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=5, max_length=150)
    description: str = Field(min_length=10, max_length=5000)
    category_id: int = Field(gt=0)
    is_anonymous: bool = False

    @field_validator("title", "description")
    @classmethod
    def strip_text(cls, v: str) -> str:
        return v.strip()


class IssueUpdate(BaseModel):
    """Owner apna open issue edit kar sakta hai (sirf title/description)."""

    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = Field(default=None, min_length=5, max_length=150)
    description: Optional[str] = Field(default=None, min_length=10, max_length=5000)

    @field_validator("title", "description")
    @classmethod
    def strip_text(cls, v):
        return v.strip() if isinstance(v, str) else v


class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    new_status: str
    note: Optional[str] = Field(default=None, max_length=500)

    @field_validator("new_status")
    @classmethod
    def valid_status(cls, v: str) -> str:
        if v not in IssueStatus.ALL:
            raise ValueError(f"status must be one of {list(IssueStatus.ALL)}")
        return v


class PriorityUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    priority: str

    @field_validator("priority")
    @classmethod
    def valid_priority(cls, v: str) -> str:
        if v not in Priority.ALL:
            raise ValueError(f"priority must be one of {list(Priority.ALL)}")
        return v


# ---------- Issue output ----------
class IssueRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    category_id: int
    category_name: Optional[str] = None
    campus_id: Optional[int] = None
    creator_id: Optional[int] = None  # anonymous issue par owner ke alawa None
    status: str
    priority: str
    is_anonymous: bool
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None


class IssueListResponse(BaseModel):
    items: List[IssueRead]
    total: int
    page: int
    page_size: int
    total_pages: int


class StatusHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    issue_id: int
    old_status: Optional[str] = None
    new_status: str
    changed_by_id: Optional[int] = None
    note: Optional[str] = None
    created_at: datetime
