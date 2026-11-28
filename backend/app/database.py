import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from uuid import uuid4


class DuplicateEmailError(Exception):
    pass


class ConversationOwnershipError(Exception):
    pass


class ConversationLimitError(Exception):
    pass


class Database:
    def __init__(self, path: str) -> None:
        self._uri = path == ":memory:"
        if self._uri:
            self._path = f"file:sorachat-{uuid4().hex}?mode=memory&cache=shared"
            self._keeper = sqlite3.connect(
                self._path,
                uri=True,
                check_same_thread=False,
            )
        else:
            database_path = Path(path).expanduser()
            database_path.parent.mkdir(parents=True, exist_ok=True)
            self._path = str(database_path)
            self._keeper = None
        self.initialize()

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(
            self._path,
            uri=self._uri,
            timeout=10,
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connection() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    created_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    expires_at INTEGER NOT NULL,
                    created_at INTEGER NOT NULL
                );
                CREATE INDEX IF NOT EXISTS sessions_expiry_idx
                    ON sessions(expires_at);
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    agent_state TEXT NOT NULL,
                    updated_at INTEGER NOT NULL
                );
                CREATE INDEX IF NOT EXISTS conversations_user_updated_idx
                    ON conversations(user_id, updated_at DESC);
                CREATE TABLE IF NOT EXISTS messages (
                    conversation_id TEXT NOT NULL
                        REFERENCES conversations(id) ON DELETE CASCADE,
                    id TEXT NOT NULL,
                    position INTEGER NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                    content TEXT NOT NULL,
                    created_at INTEGER NOT NULL,
                    PRIMARY KEY(conversation_id, id),
                    UNIQUE(conversation_id, position)
                );
                """
            )

    def create_user(
        self,
        *,
        user_id: str,
        email: str,
        password_hash: str,
        created_at: int,
    ) -> None:
        try:
            with self.connection() as connection:
                connection.execute(
                    """
                    INSERT INTO users (id, email, password_hash, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (user_id, email, password_hash, created_at),
                )
        except sqlite3.IntegrityError as error:
            raise DuplicateEmailError from error

    def get_user_by_email(self, email: str) -> dict[str, str] | None:
        with self.connection() as connection:
            row = connection.execute(
                """
                SELECT id, email, password_hash
                FROM users
                WHERE email = ?
                """,
                (email,),
            ).fetchone()
        return dict(row) if row is not None else None

    def create_session(
        self,
        *,
        token_hash: str,
        user_id: str,
        created_at: int,
        expires_at: int,
    ) -> None:
        with self.connection() as connection:
            connection.execute(
                "DELETE FROM sessions WHERE expires_at <= ?",
                (created_at,),
            )
            connection.execute(
                """
                INSERT INTO sessions (token_hash, user_id, expires_at, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (token_hash, user_id, expires_at, created_at),
            )

    def get_user_for_session(
        self,
        *,
        token_hash: str,
        now: int,
    ) -> dict[str, str] | None:
        with self.connection() as connection:
            row = connection.execute(
                """
                SELECT users.id, users.email
                FROM sessions
                JOIN users ON users.id = sessions.user_id
                WHERE sessions.token_hash = ? AND sessions.expires_at > ?
                """,
                (token_hash, now),
            ).fetchone()
        return dict(row) if row is not None else None

    def delete_session(self, token_hash: str) -> None:
        with self.connection() as connection:
            connection.execute(
                "DELETE FROM sessions WHERE token_hash = ?",
                (token_hash,),
            )

    def conversation_exists(self, *, user_id: str, conversation_id: str) -> bool:
        with self.connection() as connection:
            row = connection.execute(
                """
                SELECT 1
                FROM conversations
                WHERE id = ? AND user_id = ?
                """,
                (conversation_id, user_id),
            ).fetchone()
        return row is not None

    def list_conversations(self, user_id: str) -> list[dict[str, object]]:
        with self.connection() as connection:
            rows = connection.execute(
                """
                SELECT
                    conversations.id,
                    conversations.title,
                    conversations.agent_state,
                    conversations.updated_at,
                    messages.id AS message_id,
                    messages.role,
                    messages.content,
                    messages.created_at
                FROM conversations
                LEFT JOIN messages
                    ON messages.conversation_id = conversations.id
                WHERE conversations.user_id = ?
                ORDER BY conversations.updated_at DESC, messages.position ASC
                """,
                (user_id,),
            ).fetchall()

        conversations: dict[str, dict[str, object]] = {}
        for row in rows:
            conversation_id = str(row["id"])
            conversation = conversations.setdefault(
                conversation_id,
                {
                    "id": conversation_id,
                    "title": row["title"],
                    "agentState": json.loads(row["agent_state"]),
                    "updatedAt": row["updated_at"],
                    "messages": [],
                },
            )
            if row["message_id"] is not None:
                messages = conversation["messages"]
                if isinstance(messages, list):
                    messages.append(
                        {
                            "id": row["message_id"],
                            "role": row["role"],
                            "content": row["content"],
                            "createdAt": row["created_at"],
                        }
                    )
        return list(conversations.values())

    def save_conversation(
        self,
        *,
        user_id: str,
        conversation_id: str,
        title: str,
        agent_state: dict[str, object],
        messages: list[dict[str, object]],
        updated_at: int,
    ) -> dict[str, object]:
        with self.connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT user_id FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
            if existing is not None and existing["user_id"] != user_id:
                raise ConversationOwnershipError
            if existing is None:
                count = connection.execute(
                    "SELECT COUNT(*) FROM conversations WHERE user_id = ?",
                    (user_id,),
                ).fetchone()[0]
                if count >= 50:
                    raise ConversationLimitError
                connection.execute(
                    """
                    INSERT INTO conversations
                        (id, user_id, title, agent_state, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        conversation_id,
                        user_id,
                        title,
                        json.dumps(agent_state),
                        updated_at,
                    ),
                )
            else:
                connection.execute(
                    """
                    UPDATE conversations
                    SET title = ?, agent_state = ?, updated_at = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (
                        title,
                        json.dumps(agent_state),
                        updated_at,
                        conversation_id,
                        user_id,
                    ),
                )

            connection.execute(
                "DELETE FROM messages WHERE conversation_id = ?",
                (conversation_id,),
            )
            connection.executemany(
                """
                INSERT INTO messages
                    (conversation_id, id, position, role, content, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        conversation_id,
                        str(message["id"]),
                        position,
                        str(message["role"]),
                        str(message["content"]),
                        int(message["createdAt"]),
                    )
                    for position, message in enumerate(messages)
                ],
            )

        saved = next(
            (
                conversation
                for conversation in self.list_conversations(user_id)
                if conversation["id"] == conversation_id
            ),
            None,
        )
        if saved is None:
            raise RuntimeError("Saved conversation could not be reloaded.")
        return saved

    def delete_conversation(
        self,
        *,
        user_id: str,
        conversation_id: str,
    ) -> bool:
        with self.connection() as connection:
            cursor = connection.execute(
                "DELETE FROM conversations WHERE id = ? AND user_id = ?",
                (conversation_id, user_id),
            )
        return cursor.rowcount == 1
