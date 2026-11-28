import base64
import hashlib
import hmac
import secrets
import time
from fastapi import HTTPException, Request, status

from app.database import Database

SESSION_COOKIE_NAME = "sorachat_session"
SESSION_TTL_SECONDS = 60 * 60 * 24 * 14
SCRYPT_COST = 2**14


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived_key = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_COST,
        r=8,
        p=1,
        dklen=64,
        maxmem=64 * 1024 * 1024,
    )
    salt_value = base64.urlsafe_b64encode(salt).decode("ascii")
    key_value = base64.urlsafe_b64encode(derived_key).decode("ascii")
    return f"scrypt${salt_value}${key_value}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, salt_value, key_value = password_hash.split("$", 2)
        if algorithm != "scrypt":
            return False
        salt = base64.urlsafe_b64decode(salt_value)
        expected_key = base64.urlsafe_b64decode(key_value)
        actual_key = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=SCRYPT_COST,
            r=8,
            p=1,
            dklen=len(expected_key),
            maxmem=64 * 1024 * 1024,
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual_key, expected_key)


def create_session(database: Database, user_id: str) -> str:
    now = int(time.time())
    token = secrets.token_urlsafe(32)
    database.create_session(
        token_hash=hashlib.sha256(token.encode("ascii")).hexdigest(),
        user_id=user_id,
        created_at=now,
        expires_at=now + SESSION_TTL_SECONDS,
    )
    return token


def get_current_user(request: Request) -> dict[str, str]:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in to continue.",
        )
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    database: Database = request.app.state.database
    user = database.get_user_for_session(
        token_hash=token_hash,
        now=int(time.time()),
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in to continue.",
        )
    return user


def delete_session(database: Database, token: str | None) -> None:
    if not token:
        return
    database.delete_session(hashlib.sha256(token.encode("utf-8")).hexdigest())
