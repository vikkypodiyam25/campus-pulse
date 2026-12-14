from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from app.core.constants import IssueStatus, Priority, ISSUE_CATEGORIES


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

    title: str = Field(min_length=5, max_length=120)
    description: str = Field(min_length=10, max_length=2000)
    category_id: int = Field(gt=0)
    campus_id: Optional[int] = Field(default=None, gt=0)
    is_anonymous: bool = False

    @field_validator("title", "description")
    @classmethod
    def strip_text(cls, v: str, info: ValidationInfo) -> str:
        v = v.strip()
        minimum = 5 if info.field_name == "title" else 10
        if len(v) < minimum:
            raise ValueError(f"{info.field_name} must contain at least {minimum} non-space characters")
        return v


class IssueUpdate(BaseModel):
    """Owner apna open issue edit kar sakta hai (sirf title/description)."""

    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = Field(default=None, min_length=5, max_length=120)
    description: Optional[str] = Field(default=None, min_length=10, max_length=2000)

    @field_validator("title", "description")
    @classmethod
    def strip_text(cls, v, info: ValidationInfo):
        if not isinstance(v, str):
            return v
        v = v.strip()
        minimum = 5 if info.field_name == "title" else 10
        if len(v) < minimum:
            raise ValueError(f"{info.field_name} must contain at least {minimum} non-space characters")
        return v


class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    new_status: str
    note: Optional[str] = Field(default=None, max_length=2000)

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
    is_reporter: bool = False
    can_reopen: bool = False
    status: str
    priority: str
    is_anonymous: bool
    is_private: bool = False
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    first_response_at: Optional[datetime] = None
    last_reopened_at: Optional[datetime] = None
    merged_into_id: Optional[int] = None
    is_overdue: bool = False
    first_response_overdue: bool = False
    resolve_overdue: bool = False
    is_escalated: bool = False
    escalation_reason: Optional[str] = None
    priority_score: float = 0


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


class RevealRequest(BaseModel):
    reason: str = Field(min_length=10, max_length=1000)

    @field_validator("reason")
    @classmethod
    def strip_reason(cls, value):
        value = value.strip()
        if len(value) < 10:
            raise ValueError("reason must contain at least 10 non-space characters")
        return value
