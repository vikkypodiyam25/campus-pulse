from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ModerationSchema(BaseModel):
    report_id: int
    action: Literal["approve", "reject"]
    reason: str | None = None


class ModerationResponse(BaseModel):
    id: int
    report_id: int
    actor_id: int
    action: Literal["approve", "reject"]
    reason: str | None = None

    model_config = ConfigDict(from_attributes=True)


class EscalationSchema(BaseModel):
    report_id: int = Field(gt=0)
    reason: str = Field(min_length=3, max_length=1000)
