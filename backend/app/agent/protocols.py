from typing import Protocol
from uuid import UUID


class ChatAgent(Protocol):
    async def respond(self, message: str, conversation_id: UUID) -> str: ...
