import asyncio
import json
from collections.abc import AsyncIterator
from uuid import UUID

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Response
from pydantic_ai import Agent
from pydantic_ai.exceptions import ModelAPIError
from pydantic_ai.models.test import TestModel
from pydantic_ai.ui import StateDeps

from app.agent.google_agent import GoogleChatAgent, SafeAGUIEventStream
from app.config.settings import Settings
from app.main import create_app
from app.schemas.chat import ChatRequest
from app.schemas.chat_state import ChatSharedState
from app.services.chat_service import ChatService


class StubChatAgent:
    async def respond(self, message: str, conversation_id: UUID) -> str:
        del message, conversation_id
        return "Test-only agent response"


class FailingChatAgent:
    async def respond(self, message: str, conversation_id: UUID) -> str:
        del message, conversation_id
        raise ModelAPIError("gemini-test", "sensitive provider details")


def make_app(chat_service: ChatService | None = None) -> FastAPI:
    settings = Settings(
        environment="test",
        frontend_origin="http://127.0.0.1:5173",
        database_path=":memory:",
        google_api_key=None,
    )
    return create_app(settings=settings, chat_service=chat_service)


def send_request(
    app: FastAPI,
    method: str,
    path: str,
    **kwargs: object,
) -> Response:
    async def request() -> Response:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(request())


def send_authenticated_request(
    app: FastAPI,
    method: str,
    path: str,
    **kwargs: object,
) -> Response:
    async def request() -> Response:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            registration = await client.post(
                "/api/auth/register",
                json={
                    "email": "test@example.com",
                    "password": "test-password-123",
                },
            )
            assert registration.status_code == 201
            return await client.request(method, path, **kwargs)

    return asyncio.run(request())


async def register_test_user(client: AsyncClient) -> None:
    response = await client.post(
        "/api/auth/register",
        json={
            "email": "test@example.com",
            "password": "test-password-123",
        },
    )
    assert response.status_code == 201


def test_health_check() -> None:
    response = send_request(make_app(), "GET", "/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_unknown_route_returns_consistent_error() -> None:
    response = send_request(make_app(), "GET", "/missing")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "not_found",
            "message": "Resource not found.",
        }
    }


def test_chat_contract_with_test_only_agent() -> None:
    response = send_authenticated_request(
        make_app(ChatService(agent=StubChatAgent())),
        "POST",
        "/api/chat",
        json={"message": "Explain this", "conversation_id": None},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["response"] == "Test-only agent response"
    assert UUID(body["conversation_id"])


def test_chat_uses_existing_conversation_id() -> None:
    conversation_id = UUID("06b7d4be-c297-4a2d-8891-33bb045fef28")
    response = send_authenticated_request(
        make_app(ChatService(agent=StubChatAgent())),
        "POST",
        "/api/chat",
        json={
            "message": "Continue",
            "conversation_id": str(conversation_id),
        },
    )

    assert response.status_code == 200
    assert response.json()["conversation_id"] == str(conversation_id)


@pytest.mark.parametrize(
    "payload",
    [
        {"message": "   "},
        {"message": "x" * 12_001},
        {"message": "Hello", "unexpected": True},
        {"message": "Hello", "conversation_id": "not-a-uuid"},
    ],
)
def test_invalid_chat_requests_return_sanitized_validation_error(
    payload: dict[str, object],
) -> None:
    response = send_authenticated_request(
        make_app(),
        "POST",
        "/api/chat",
        json=payload,
    )

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "validation_error",
            "message": "Request validation failed.",
        }
    }


def test_chat_reports_unconfigured_agent_without_fake_response() -> None:
    response = send_authenticated_request(
        make_app(),
        "POST",
        "/api/chat",
        json={"message": "Hello"},
    )

    assert response.status_code == 503
    assert response.json() == {
        "error": {
            "code": "agent_not_configured",
            "message": "AI chat is not configured yet.",
        }
    }


def test_chat_sanitizes_provider_failures() -> None:
    response = send_authenticated_request(
        make_app(ChatService(agent=FailingChatAgent())),
        "POST",
        "/api/chat",
        json={"message": "Hello"},
    )

    assert response.status_code == 502
    assert response.json() == {
        "error": {
            "code": "provider_error",
            "message": "The AI provider could not complete this request.",
        }
    }
    assert "sensitive provider details" not in response.text


def test_ag_ui_reports_unconfigured_agent_without_fabricated_answer() -> None:
    response = send_authenticated_request(
        make_app(),
        "POST",
        "/api/ag-ui",
        json={},
    )

    assert response.status_code == 503
    assert response.json() == {
        "error": {
            "code": "agent_not_configured",
            "message": "AI chat is not configured yet.",
        }
    }


def test_cors_allows_only_configured_frontend_origin() -> None:
    app = make_app()
    allowed = send_request(
        app,
        "OPTIONS",
        "/api/chat",
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    denied = send_request(
        app,
        "OPTIONS",
        "/api/chat",
        headers={
            "Origin": "https://example.invalid",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == (
        "http://127.0.0.1:5173"
    )
    assert allowed.headers["access-control-allow-credentials"] == "true"
    assert "access-control-allow-origin" not in denied.headers


def test_chat_request_strips_valid_message() -> None:
    request = ChatRequest(message="  hello  ")

    assert request.message == "hello"


def test_ag_ui_route_returns_protocol_events() -> None:
    app = make_app()
    agent = Agent(
        TestModel(custom_output_text="Test-only AG-UI response"),
        deps_type=StateDeps[ChatSharedState],
    )
    agent.tool(GoogleChatAgent._record_turn_completed)
    app.state.agui_agent = agent
    async def request() -> Response:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            await register_test_user(client)
            conversation_id = "06b7d4be-c297-4a2d-8891-33bb045fef28"
            saved_conversation = await client.put(
                f"/api/conversations/{conversation_id}",
                json={
                    "title": "Hello",
                    "messages": [
                        {
                            "id": "5b2a1ad9-b780-4ad0-9c8b-4ddca9304daf",
                            "role": "user",
                            "content": "Hello",
                            "createdAt": 1,
                        }
                    ],
                    "agentState": {
                        "conversation_id": conversation_id,
                        "turn_count": 0,
                        "response_style": "balanced",
                    },
                },
            )
            assert saved_conversation.status_code == 200
            return await client.post(
                "/api/ag-ui",
                headers={"Accept": "text/event-stream"},
                json={
                    "threadId": conversation_id,
                    "runId": "d41c832c-8a7f-4d05-b272-bb06be343b10",
                    "messages": [
                        {
                            "id": "5b2a1ad9-b780-4ad0-9c8b-4ddca9304daf",
                            "role": "user",
                            "content": "Hello",
                        }
                    ],
                    "state": {
                        "conversation_id": conversation_id,
                        "turn_count": 0,
                        "response_style": "balanced",
                    },
                    "tools": [],
                    "context": [],
                },
            )

    response = asyncio.run(request())

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = [
        json.loads(line.removeprefix("data: "))
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]
    assert events[0]["type"] == "RUN_STARTED"
    assert "".join(
        event["delta"]
        for event in events
        if event["type"] == "TEXT_MESSAGE_CONTENT"
    ) == "Test-only AG-UI response"
    state_events = [
        event for event in events if event["type"] == "STATE_SNAPSHOT"
    ]
    assert state_events[0]["snapshot"]["conversation_id"] == (
        "06b7d4be-c297-4a2d-8891-33bb045fef28"
    )
    assert state_events[0]["snapshot"]["turn_count"] == 1
    assert state_events[0]["snapshot"]["response_style"] == "balanced"
    assert events[-1]["type"] == "RUN_FINISHED"


@pytest.mark.parametrize(
    "state",
    [
        {
            "conversation_id": "06b7d4be-c297-4a2d-8891-33bb045fef28",
            "turn_count": 0,
            "response_style": "unsupported",
        },
        {
            "conversation_id": "d41c832c-8a7f-4d05-b272-bb06be343b10",
            "turn_count": 0,
            "response_style": "balanced",
        },
    ],
)
def test_ag_ui_rejects_invalid_or_mismatched_shared_state(
    state: dict[str, object],
) -> None:
    app = make_app()
    app.state.agui_agent = Agent(
        TestModel(custom_output_text="Test-only response"),
        deps_type=StateDeps[ChatSharedState],
    )
    response = send_authenticated_request(
        app,
        "POST",
        "/api/ag-ui",
        json={
            "threadId": "06b7d4be-c297-4a2d-8891-33bb045fef28",
            "runId": "d41c832c-8a7f-4d05-b272-bb06be343b10",
            "messages": [
                {
                    "id": "message-1",
                    "role": "user",
                    "content": "Hello",
                }
            ],
            "state": state,
            "tools": [],
            "context": [],
        },
    )

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "validation_error",
            "message": "Request validation failed.",
        }
    }


def test_ag_ui_error_event_does_not_expose_exception_text() -> None:
    async def get_error_event() -> str:
        stream = SafeAGUIEventStream()
        events = [
            event
            async for event in stream.on_error(
                RuntimeError("sensitive provider response")
            )
        ]
        return events[0].message

    message = asyncio.run(get_error_event())

    assert message.startswith("Gemini could not complete this request.")
    assert "sensitive provider response" not in message


def test_ag_ui_rejects_oversized_user_messages() -> None:
    app = make_app()
    app.state.agui_agent = Agent(
        TestModel(custom_output_text="Test-only response"),
        deps_type=StateDeps[ChatSharedState],
    )
    response = send_authenticated_request(
        app,
        "POST",
        "/api/ag-ui",
        json={
            "threadId": "06b7d4be-c297-4a2d-8891-33bb045fef28",
            "runId": "d41c832c-8a7f-4d05-b272-bb06be343b10",
            "messages": [
                {
                    "id": "message-1",
                    "role": "user",
                    "content": "x" * 12_001,
                }
            ],
        },
    )

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "validation_error",
            "message": "Request validation failed.",
        }
    }


def test_api_rejects_oversized_content_length() -> None:
    response = send_request(
        make_app(),
        "POST",
        "/api/chat",
        headers={"content-length": "1000001"},
        content=b"",
    )

    assert response.status_code == 413
    assert response.json() == {
        "error": {
            "code": "request_too_large",
            "message": "Request body exceeds the allowed size.",
        }
    }


def test_api_rejects_oversized_chunked_body() -> None:
    async def request() -> Response:
        async def oversized_body() -> AsyncIterator[bytes]:
            yield b"x" * 600_000
            yield b"x" * 400_001

        async with AsyncClient(
            transport=ASGITransport(app=make_app()),
            base_url="http://testserver",
        ) as client:
            return await client.post(
                "/api/chat",
                headers={"content-type": "application/json"},
                content=oversized_body(),
            )

    response = asyncio.run(request())

    assert response.status_code == 413
    assert response.json() == {
        "error": {
            "code": "request_too_large",
            "message": "Request body exceeds the allowed size.",
        }
    }
