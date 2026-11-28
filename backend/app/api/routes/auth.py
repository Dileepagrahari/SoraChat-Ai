import time
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, Response, status

from app.database import Database, DuplicateEmailError
from app.schemas.auth import AccountCredentials, UserResponse
from app.security import (
    SESSION_COOKIE_NAME,
    SESSION_TTL_SECONDS,
    create_session,
    delete_session,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["authentication"])


def _set_session_cookie(request: Request, response: Response, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        secure=request.app.state.settings.environment == "production",
        samesite="strict",
        path="/",
    )


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: AccountCredentials,
    request: Request,
    response: Response,
) -> UserResponse:
    database: Database = request.app.state.database
    user_id = str(uuid4())
    try:
        database.create_user(
            user_id=user_id,
            email=payload.email,
            password_hash=hash_password(payload.password),
            created_at=int(time.time()),
        )
    except DuplicateEmailError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from error

    _set_session_cookie(
        request,
        response,
        create_session(database, user_id),
    )
    return UserResponse(email=payload.email)


@router.post("/login", response_model=UserResponse)
def login(
    payload: AccountCredentials,
    request: Request,
    response: Response,
) -> UserResponse:
    database: Database = request.app.state.database
    user = database.get_user_by_email(payload.email)
    if user is None or not verify_password(
        payload.password,
        user["password_hash"],
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect.",
        )

    _set_session_cookie(
        request,
        response,
        create_session(database, user["id"]),
    )
    return UserResponse(email=user["email"])


@router.get("/me", response_model=UserResponse)
def current_user(request: Request) -> UserResponse:
    user = get_current_user(request)
    return UserResponse(email=user["email"])


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response) -> Response:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    delete_session(request.app.state.database, token)
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        secure=request.app.state.settings.environment == "production",
        samesite="strict",
        path="/",
    )
    response.status_code = status.HTTP_204_NO_CONTENT
    return response
