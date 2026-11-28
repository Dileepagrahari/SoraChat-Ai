# Architecture

## Overview

SoraChat is a single-page React application with a modular FastAPI backend.
The backend owns account sessions and SQLite conversation records. The browser
owns transient UI state and submits bounded history to the AG-UI agent. The
backend also owns the provider credential, request validation, and provider
communication.

## Request and response flow

```text
ChatComposer
  -> ChatWorkspace
  -> useChat
      -> conversationService (create, append, update)
      -> conversationApi (authenticated SQLite persistence)
      -> chatApi (bounded history + cookie-authenticated AG-UI HttpAgent)
          -> POST /api/ag-ui (HTTP/SSE)
              -> session and conversation ownership checks
              -> request validation and size limit
              -> Pydantic AI AGUIAdapter.dispatch_request
              -> StateDeps[ChatSharedState]
              -> GoogleChatAgent / Google Gemini
              -> AG-UI events (text, state snapshot, finish/error)
      -> assistant message and state saved to the user's SQLite history

The authentication screen issues a session cookie through `/api/auth/register`
or `/api/auth/login`. Conversations are loaded after authentication; signing out
unmounts the account's chat state.
```

The frontend uses the official `@ag-ui/client` `HttpAgent`. The FastAPI route
uses Pydantic AI's official `AGUIAdapter.dispatch_request`; this is the AG-UI
protocol, not a project-specific imitation. The backend returns SSE protocol
events. The current UI waits for the run result and then renders the completed
assistant message; it does not render text deltas live.

## Shared state

`ChatSharedState` is a Pydantic model with:

- `conversation_id`: UUID matching the AG-UI thread ID.
- `turn_count`: bounded non-negative integer.
- `response_style`: one of `balanced`, `concise`, or `detailed`.

The client sends its state on each AG-UI run. `StateDeps[ChatSharedState]`
allows Pydantic AI to validate and isolate that state for the request. The
route also rejects malformed state and a state/thread ID mismatch before
dispatch. The agent's `record_turn_completed` tool increments `turn_count` and
emits a real AG-UI `STATE_SNAPSHOT` event. The frontend consumes the resulting
state through `HttpAgent`.

Client-provided history and state are untrusted. Each AG-UI thread must already
belong to the authenticated user. The server validates persisted message shapes
and conversation IDs, and scopes conversation read, update, and delete queries
to the session's account.

## Backend layers

- `app/config/settings.py`: environment and `.env` configuration.
- `app/api/routes/`: health, authentication, conversation persistence,
  stateless chat, and AG-UI endpoints.
- `app/database.py`: SQLite schema and account/session/conversation queries.
- `app/security.py`: scrypt password hashing and opaque session-cookie checks.
- `app/schemas/`: request/response and shared-state Pydantic models.
- `app/services/chat_service.py`: one-turn chat orchestration and provider
  error translation.
- `app/agent/`: Google Gemini provider construction and AG-UI safe error events.
- `app/middleware/request_size.py`: streaming size bound for `/api/` requests.
- `tests/`: API, validation, CORS, error, request-size, and AG-UI protocol tests.

`POST /api/chat` is a stateless one-turn contract and requires authentication.
The frontend uses `/api/ag-ui`, where the client submits a bounded message
history on each run. The server stores each user's conversation records in a
local SQLite database and verifies ownership before agent execution.

## Frontend layers

- `components/`: reusable sidebar, composer, status, Markdown, and copy UI.
- `features/chat/ChatWorkspace.tsx`: composes the active chat workspace.
- `hooks/useChat.ts`: conversation selection and request state transitions.
- `services/`: API transport, authentication, and conversation operations.
- `types/`: frontend message, conversation, and shared-state contracts.
- `utils/`: IDs and conversation-title derivation.

The hook associates every pending request/error with a conversation ID, guards
against concurrent submissions, and persists the current history before and
after a response. Existing localStorage histories are not automatically
assigned to an account.

## Configuration and errors

`GOOGLE_API_KEY` is a backend-only secret and is wrapped as `SecretStr` in
settings. `SORACHAT_GOOGLE_MODEL` selects the Gemini model. CORS allows only
`SORACHAT_FRONTEND_ORIGIN` and credentials for the HttpOnly session cookie.
`SORACHAT_DATABASE_PATH` selects the SQLite file.

Request validation and provider errors use sanitized response shapes. The
AG-UI stream emits a generic `RUN_ERROR` message rather than returning provider
exception details to the browser.

## Deliberate scope and limitations

- SQLite history is local to one backend instance and has no backups or
  cross-instance coordination.
- No rate limiting, email verification, password recovery, or public deployment
  configuration.
- No frontend automated test framework yet.
- The API liveness check does not verify model-provider availability.

## References

- [Pydantic AI AG-UI integration](https://pydantic.dev/docs/ai/integrations/ui/ag-ui/)
- [AG-UI shared-state example](https://dojo.ag-ui.com/pydantic-ai/feature/shared_state?view=readme)
