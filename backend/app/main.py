import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes import auth, chat, conversations, health
from app.agent.google_agent import GoogleChatAgent
from app.config.settings import Settings, get_settings
from app.database import Database
from app.middleware.request_size import RequestBodySizeLimitMiddleware
from app.schemas.common import ErrorResponse
from app.services.chat_service import (
    AgentNotConfiguredError,
    ChatProviderError,
    ChatService,
)

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    chat_service: ChatService | None = None,
) -> FastAPI:
    configured_settings = settings or get_settings()
    application = FastAPI(
        title=configured_settings.app_name,
        description="SoraChat AI API foundation.",
        version="0.1.0",
    )
    application.state.settings = configured_settings
    application.state.database = Database(configured_settings.database_path)
    if chat_service is None:
        agent = None
        if configured_settings.google_api_key is not None:
            agent = GoogleChatAgent(
                api_key=configured_settings.google_api_key.get_secret_value(),
                model_name=configured_settings.google_model,
            )
        chat_service = ChatService(agent=agent)
        application.state.agui_agent = (
            agent.pydantic_agent if isinstance(agent, GoogleChatAgent) else None
        )
    else:
        application.state.agui_agent = None
    application.state.chat_service = chat_service
    application.add_middleware(RequestBodySizeLimitMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[configured_settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type"],
        max_age=600,
    )

    @application.exception_handler(AgentNotConfiguredError)
    async def handle_unconfigured_agent(
        request: Request,
        error: AgentNotConfiguredError,
    ) -> JSONResponse:
        del request, error
        body = ErrorResponse(
            error={
                "code": "agent_not_configured",
                "message": "AI chat is not configured yet.",
            }
        )
        return JSONResponse(status_code=503, content=body.model_dump())

    @application.exception_handler(ChatProviderError)
    async def handle_provider_error(
        request: Request,
        error: ChatProviderError,
    ) -> JSONResponse:
        del request
        cause_type = type(error.__cause__).__name__ if error.__cause__ else "unknown"
        logger.error("AI provider request failed (type=%s)", cause_type)
        body = ErrorResponse(
            error={
                "code": "provider_error",
                "message": "The AI provider could not complete this request.",
            }
        )
        return JSONResponse(status_code=502, content=body.model_dump())

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request,
        error: RequestValidationError,
    ) -> JSONResponse:
        del request, error
        body = ErrorResponse(
            error={
                "code": "validation_error",
                "message": "Request validation failed.",
            }
        )
        return JSONResponse(status_code=422, content=body.model_dump())

    @application.exception_handler(StarletteHTTPException)
    async def handle_http_error(
        request: Request,
        error: StarletteHTTPException,
    ) -> JSONResponse:
        del request
        code, message = {
            401: ("unauthorized", "Sign in to continue."),
            403: ("forbidden", "You are not allowed to perform this action."),
            404: ("not_found", "Resource not found."),
            405: ("method_not_allowed", "Method not allowed."),
            409: ("conflict", "The requested resource conflicts with existing data."),
            413: (
                "request_too_large",
                "Request body exceeds the allowed size.",
            ),
        }.get(
            error.status_code,
            ("http_error", "The request could not be completed."),
        )
        body = ErrorResponse(error={"code": code, "message": message})
        return JSONResponse(
            status_code=error.status_code,
            content=body.model_dump(),
            headers=error.headers,
        )

    @application.exception_handler(Exception)
    async def handle_unexpected_error(
        request: Request,
        error: Exception,
    ) -> JSONResponse:
        logger.error(
            "Unhandled server error for %s %s (type=%s)",
            request.method,
            request.url.path,
            type(error).__name__,
        )
        body = ErrorResponse(
            error={
                "code": "internal_error",
                "message": "An unexpected server error occurred.",
            }
        )
        return JSONResponse(status_code=500, content=body.model_dump())

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(conversations.router)
    application.include_router(chat.router)
    return application


app = create_app()
