from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# Student issue ya comment report karega
class AbuseReportCreate(BaseModel):
    issue_id: int | None = Field(default=None, gt=0)
    comment_id: int | None = Field(default=None, gt=0)

    reason: str = Field(
        min_length=3,
        max_length=100
    )

    description: str | None = Field(
        default=None,
        max_length=1000
    )

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Reason must contain at least 3 characters")
        return value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @model_validator(mode="after")
    def validate_report_target(self):
        if (self.issue_id is None) == (self.comment_id is None):
            raise ValueError(
                "Provide either issue_id or comment_id, not both."
            )

        return self

# API report details return karegi
class AbuseReportResponse(BaseModel):
    id: int
    reporter_id: int
    issue_id: int | None
    comment_id: int | None
    reason: str
    description: str | None
    status: str
    created_at: datetime
    reviewed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)

# Analytics report filter
class ReportFilter(BaseModel):
    campus_id: int | None = Field(default=None, gt=0)
    status: Literal["pending", "reviewed", "dismissed"] | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None

    @model_validator(mode="after")
    def validate_date_range(self):
        if self.start_date is not None and self.end_date is not None:
            if self.start_date > self.end_date:
                raise ValueError("start_date cannot be after end_date.")

        return self

# Analytics response
class ReportAnalyticsResponse(BaseModel):
    total_reports: int
    pending_reports: int
    reviewed_reports: int
    dismissed_reports: int