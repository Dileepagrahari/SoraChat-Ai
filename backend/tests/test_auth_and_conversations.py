import asyncio
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic_ai import Agent
from pydantic_ai.models.test import TestModel
from pydantic_ai.ui import StateDeps

from app.agent.google_agent import GoogleChatAgent
from app.config.settings import Settings
from app.main import create_app
from app.schemas.chat_state import ChatSharedState

TEST_EMAIL = "ada@example.com"
TEST_PASSWORD = "correct-horse-battery-staple"


def make_app(database_path: str = ":memory:") -> FastAPI:
    return create_app(
        settings=Settings(
            environment="test",
            frontend_origin="http://127.0.0.1:5173",
            database_path=database_path,
            google_api_key=None,
        )
    )


async def register(
    client: AsyncClient,
    email: str = TEST_EMAIL,
    password: str = TEST_PASSWORD,
) -> Any:
    return await client.post(
        "/api/auth/register",
        json={"email": email, "password": password},
    )


def conversation_payload(conversation_id: str) -> dict[str, object]:
    return {
        "title": "Project notes",
        "messages": [
            {
                "id": str(uuid4()),
                "role": "user",
                "content": "Remember this privately.",
                "createdAt": 1_700_000_000_000,
            },
            {
                "id": str(uuid4()),
                "role": "assistant",
                "content": "Saved to this account.",
                "createdAt": 1_700_000_001_000,
            },
        ],
        "agentState": {
            "conversation_id": conversation_id,
            "turn_count": 1,
            "response_style": "balanced",
        },
    }


def test_registration_creates_hashed_password_and_secure_session_cookie() -> None:
    app = make_app()

    async def request() -> tuple[Any, Any, Any]:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            response = await register(client, "ADA@Example.com")
            incorrect_login = await client.post(
                "/api/auth/login",
                json={
                    "email": "ada@example.com",
                    "password": "incorrect-password",
                },
            )
            current_user = await client.get("/api/auth/me")
            logout = await client.post("/api/auth/logout")
            after_logout = await client.get("/api/auth/me")
            return response, incorrect_login, current_user, (logout, after_logout)

    registration, incorrect_login, current_user, (logout, after_logout) = (
        asyncio.run(request())
    )

    assert registration.status_code == 201
    assert registration.json() == {"email": "ada@example.com"}
    assert incorrect_login.status_code == 401
    cookie = registration.headers["set-cookie"]
    assert "httponly" in cookie.lower()
    assert "samesite=strict" in cookie.lower()
    assert current_user.status_code == 200
    assert current_user.json() == {"email": "ada@example.com"}
    assert logout.status_code == 204
    assert after_logout.status_code == 401

    with app.state.database.connection() as connection:
        user = connection.execute(
            "SELECT password_hash FROM users WHERE email = ?",
            ("ada@example.com",),
        ).fetchone()
    assert user is not None
    assert user["password_hash"] != TEST_PASSWORD
    assert user["password_hash"].startswith("scrypt$")


def test_account_registration_rejects_duplicate_email_and_bad_input() -> None:
    app = make_app()

    async def request() -> tuple[Any, Any]:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            first = await register(client)
            duplicate = await register(client, TEST_EMAIL.upper())
            short_password = await client.post(
                "/api/auth/register",
                json={"email": "other@example.com", "password": "short"},
            )
            return first, duplicate, short_password

    first, duplicate, short_password = asyncio.run(request())

    assert first.status_code == 201
    assert duplicate.status_code == 409
    assert short_password.status_code == 422


def test_user_conversations_are_private_and_owner_checked() -> None:
    app = make_app()
    conversation_id = str(uuid4())
    test_agent = Agent(
        TestModel(custom_output_text="This must not be generated for another user."),
        deps_type=StateDeps[ChatSharedState],
    )
    test_agent.tool(GoogleChatAgent._record_turn_completed)
    app.state.agui_agent = test_agent

    async def request() -> tuple[Any, Any, Any, Any, Any, Any]:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as first_user:
            assert (await register(first_user)).status_code == 201
            saved = await first_user.put(
                f"/api/conversations/{conversation_id}",
                json=conversation_payload(conversation_id),
            )
            first_history = await first_user.get("/api/conversations")
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://testserver",
            ) as second_user:
                assert (
                    await register(
                        second_user,
                        "grace@example.com",
                        "another-correct-password",
                    )
                ).status_code == 201
                second_history = await second_user.get("/api/conversations")
                stolen_update = await second_user.put(
                    f"/api/conversations/{conversation_id}",
                    json=conversation_payload(conversation_id),
                )
                stolen_delete = await second_user.delete(
                    f"/api/conversations/{conversation_id}",
                )
                stolen_chat = await second_user.post(
                    "/api/ag-ui",
                    json={
                        "threadId": conversation_id,
                        "runId": str(uuid4()),
                        "messages": [
                            {
                                "id": str(uuid4()),
                                "role": "user",
                                "content": "Try to read another user's chat.",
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
            return (
                saved,
                first_history,
                second_history,
                stolen_update,
                stolen_delete,
                stolen_chat,
            )

    (
        saved,
        first_history,
        second_history,
        stolen_update,
        stolen_delete,
        stolen_chat,
    ) = asyncio.run(request())

    assert saved.status_code == 200
    assert len(first_history.json()) == 1
    assert first_history.json()[0]["messages"][0]["content"] == (
        "Remember this privately."
    )
    assert second_history.status_code == 200
    assert second_history.json() == []
    assert stolen_update.status_code == 404
    assert stolen_delete.status_code == 404
    assert stolen_chat.status_code == 404


def test_conversation_history_persists_between_app_restarts(
    tmp_path: Path,
) -> None:
    database_path = str(tmp_path / "sorachat.sqlite3")
    first_app = make_app(database_path)
    conversation_id = str(uuid4())

    async def create_history() -> None:
        async with AsyncClient(
            transport=ASGITransport(app=first_app),
            base_url="http://testserver",
        ) as client:
            assert (await register(client)).status_code == 201
            saved = await client.put(
                f"/api/conversations/{conversation_id}",
                json=conversation_payload(conversation_id),
            )
            assert saved.status_code == 200

    asyncio.run(create_history())

    restarted_app = make_app(database_path)

    async def login_and_load() -> tuple[Any, Any]:
        async with AsyncClient(
            transport=ASGITransport(app=restarted_app),
            base_url="http://testserver",
        ) as client:
            login = await client.post(
                "/api/auth/login",
                json={"email": TEST_EMAIL, "password": TEST_PASSWORD},
            )
            history = await client.get("/api/conversations")
            return login, history

    login, history = asyncio.run(login_and_load())

    assert login.status_code == 200
    assert history.status_code == 200
    assert history.json()[0]["id"] == conversation_id
    assert len(history.json()[0]["messages"]) == 2


def test_protected_chat_routes_require_a_valid_account_session() -> None:
    app = make_app()

    async def request() -> tuple[Any, Any]:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            history = await client.get("/api/conversations")
            chat = await client.post(
                "/api/chat",
                json={"message": "No anonymous chat"},
            )
            return history, chat

    history, chat = asyncio.run(request())

    assert history.status_code == 401
    assert chat.status_code == 401
