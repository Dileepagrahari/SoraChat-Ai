from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ChatSharedState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: UUID | None = None
    turn_count: int = Field(default=0, ge=0, le=10_000)
    response_style: Literal["balanced", "concise", "detailed"] = "balanced"
