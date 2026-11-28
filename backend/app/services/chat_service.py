from uuid import UUID, uuid4

from pydantic_ai.exceptions import ModelAPIError

from app.agent.protocols import ChatAgent
from app.schemas.chat import ChatRequest, ChatResponse


class AgentNotConfiguredError(Exception):
    """Raised when a valid chat request arrives before agent setup."""


class ChatProviderError(Exception):
    """Raised when the model provider cannot complete a request."""


class ChatService:
    def __init__(self, agent: ChatAgent | None = None) -> None:
        self._agent = agent

    async def send_message(self, request: ChatRequest) -> ChatResponse:
        if self._agent is None:
            raise AgentNotConfiguredError

        conversation_id: UUID = request.conversation_id or uuid4()
        try:
            response = await self._agent.respond(
                message=request.message,
                conversation_id=conversation_id,
            )
        except ModelAPIError as error:
            raise ChatProviderError from error
        return ChatResponse(
            response=response,
            conversation_id=conversation_id,
        )
