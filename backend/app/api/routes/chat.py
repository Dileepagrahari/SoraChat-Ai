from typing import Annotated
from uuid import UUID

from ag_ui.core import RunAgentInput
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from pydantic_ai import Agent
from pydantic_ai.ui import StateDeps
from pydantic_ai.ui.ag_ui import AGUIAdapter
from starlette.responses import Response

from app.agent.google_agent import SafeAGUIAdapter
from app.middleware.request_size import MAX_API_REQUEST_BYTES
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.chat_state import ChatSharedState
from app.schemas.common import ErrorResponse
from app.security import get_current_user
from app.services.chat_service import AgentNotConfiguredError, ChatService

router = APIRouter(prefix="/api", tags=["chat"])


def get_chat_service(request: Request) -> ChatService:
    return request.app.state.chat_service


async def validate_agui_request(request: Request) -> UUID:
    try:
        content_length = request.headers.get("content-length")
        if content_length is not None and int(content_length) > MAX_API_REQUEST_BYTES:
            raise ValueError("Request body exceeds the allowed size.")
        body = await request.body()
        if len(body) > MAX_API_REQUEST_BYTES:
            raise ValueError("Request body exceeds the allowed size.")
        payload = RunAgentInput.model_validate_json(body)
        conversation_id = UUID(payload.thread_id)
        if payload.state is not None:
            state = ChatSharedState.model_validate(payload.state)
            if state.conversation_id != conversation_id:
                raise ValueError("Shared state must match the thread ID.")
    except ValueError as error:
        raise RequestValidationError([]) from error

    if (
        len(payload.thread_id) > 128
        or len(payload.run_id) > 128
        or not 1 <= len(payload.messages) <= 100
    ):
        raise RequestValidationError([])

    total_message_characters = 0
    for message in payload.messages:
        if (
            message.role not in {"user", "assistant"}
            or not isinstance(message.content, str)
            or len(message.content) > 12_000
            or (
                message.role == "user"
                and not message.content.strip()
            )
        ):
            raise RequestValidationError([])
        total_message_characters += len(message.content)

    if total_message_characters > 120_000:
        raise RequestValidationError([])
    return conversation_id


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Send a message to the AI assistant",
    responses={
        422: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
        503: {"model": ErrorResponse, "description": "AI agent not configured"},
    },
)
async def chat(
    payload: ChatRequest,
    service: Annotated[ChatService, Depends(get_chat_service)],
    _user: Annotated[dict[str, str], Depends(get_current_user)],
) -> ChatResponse:
    del _user
    return await service.send_message(payload)


@router.post(
    "/ag-ui",
    response_class=Response,
    summary="Run the assistant using AG-UI streaming",
    responses={
        200: {"description": "AG-UI event stream"},
        422: {"model": ErrorResponse, "description": "Invalid AG-UI request"},
        503: {"model": ErrorResponse, "description": "AI agent not configured"},
    },
)
async def ag_ui_chat(
    request: Request,
    user: Annotated[dict[str, str], Depends(get_current_user)],
) -> Response:
    agent: Agent[StateDeps[ChatSharedState], str] | None = (
        request.app.state.agui_agent
    )
    if agent is None:
        raise AgentNotConfiguredError

    conversation_id = await validate_agui_request(request)
    if not request.app.state.database.conversation_exists(
        user_id=user["id"],
        conversation_id=str(conversation_id),
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )

    return await SafeAGUIAdapter.dispatch_request(
        request,
        agent=agent,
        deps=StateDeps(ChatSharedState(conversation_id=conversation_id)),
        allow_uploaded_files=False,
        manage_message_history="client",
    )
