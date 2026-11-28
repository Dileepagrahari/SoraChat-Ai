from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic.alias_generators import to_camel

from app.schemas.chat_state import ChatSharedState


class PersistedMessage(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        extra="forbid",
        populate_by_name=True,
    )

    id: UUID
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=12_000)
    created_at: int = Field(ge=0)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Messages cannot be blank.")
        return value


class ConversationWrite(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        extra="forbid",
        populate_by_name=True,
    )

    title: str = Field(min_length=1, max_length=150)
    messages: list[PersistedMessage] = Field(min_length=1, max_length=500)
    agent_state: ChatSharedState

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        title = value.strip()
        if not title:
            raise ValueError("Conversation titles cannot be blank.")
        return title

    @model_validator(mode="after")
    def validate_history(self) -> "ConversationWrite":
        if sum(len(message.content) for message in self.messages) > 120_000:
            raise ValueError("Conversation history exceeds the allowed size.")
        if len({message.id for message in self.messages}) != len(self.messages):
            raise ValueError("Conversation message IDs must be unique.")
        return self


class ConversationResponse(ConversationWrite):
    id: UUID
    updated_at: int = Field(ge=0)
