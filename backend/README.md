# SoraChat AI backend

The FastAPI backend uses Pydantic AI with Google's Gemini provider. For full
setup, environment-variable instructions, API contracts, and security notes,
see the [project README](../README.md), [architecture](../docs/ARCHITECTURE.md),
and [security review](../docs/SECURITY.md).

## Local commands

Run from this directory with Python 3.11 or newer:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Set `GOOGLE_API_KEY` in the local `.env` file. The default model is
`gemini-3.8-flash`; the default CORS origin is
`http://127.0.0.1:5173`. Accounts and conversations are stored in the ignored
SQLite file `sorachat.db` in this directory by default. The API key is never
sent to the frontend.

## Endpoints

- `GET /health`: process liveness only; it does not check Gemini availability.
- `POST /api/auth/register`, `/login`, `/me`, `/logout`: local account sessions.
- `GET /api/conversations`, `PUT /api/conversations/{id}`, and
  `DELETE /api/conversations/{id}`: authenticated, owner-scoped chat history.
- `POST /api/chat`: authenticated, stateless, one-turn JSON contract.
- `POST /api/ag-ui`: official Pydantic AI AG-UI HTTP/SSE endpoint used by the
  frontend. It requires a session and account-owned conversation, and validates
  UUID thread/shared state, message limits, and the bounded request body.
- `/docs` and `/openapi.json`: FastAPI interactive documentation/schema.

Without a configured provider key, valid chat requests return `503` rather than
a fabricated answer. Provider errors are sanitized. AG-UI errors use a generic
`RUN_ERROR` event.

Passwords are stored as scrypt hashes. Session cookies are HttpOnly and
SameSite=Strict; Secure is enabled in production mode. SQLite chat content is
not encrypted at rest. Existing browser-local histories are not imported
automatically.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```
