from typing import Literal

from pydantic import BaseModel


class ModerationSchema(BaseModel):
    report_id: int
    actor_id: int
    action: Literal["approve", "reject"]
    reason: str | None = None
