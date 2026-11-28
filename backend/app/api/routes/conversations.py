import time
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response, status

from app.database import (
    ConversationLimitError,
    ConversationOwnershipError,
    Database,
)
from app.schemas.conversation import ConversationResponse, ConversationWrite
from app.security import get_current_user

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationResponse])
def list_conversations(request: Request) -> list[ConversationResponse]:
    user = get_current_user(request)
    database: Database = request.app.state.database
    return [
        ConversationResponse.model_validate(conversation)
        for conversation in database.list_conversations(user["id"])
    ]


@router.put(
    "/{conversation_id}",
    response_model=ConversationResponse,
    responses={404: {"description": "Conversation not found"}},
)
def save_conversation(
    conversation_id: UUID,
    payload: ConversationWrite,
    request: Request,
) -> ConversationResponse:
    if payload.agent_state.conversation_id != conversation_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Conversation state must match the conversation ID.",
        )

    user = get_current_user(request)
    database: Database = request.app.state.database
    try:
        saved = database.save_conversation(
            user_id=user["id"],
            conversation_id=str(conversation_id),
            title=payload.title,
            agent_state=payload.agent_state.model_dump(mode="json"),
            messages=[
                message.model_dump(mode="json", by_alias=True)
                for message in payload.messages
            ],
            updated_at=int(time.time() * 1000),
        )
    except ConversationOwnershipError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        ) from error
    except ConversationLimitError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This account has reached the 50-conversation limit.",
        ) from error
    return ConversationResponse.model_validate(saved)


@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_conversation(
    conversation_id: UUID,
    request: Request,
) -> Response:
    user = get_current_user(request)
    database: Database = request.app.state.database
    deleted = database.delete_conversation(
        user_id=user["id"],
        conversation_id=str(conversation_id),
    )
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
