# SoraChat AI

SoraChat AI is a developer-focused chat application built for the Sorsiri
Software Development Internship assignment. The React frontend talks to a
FastAPI backend, which runs a Pydantic AI agent backed by Google's Gemini API.

See [docs/SUBMISSION_REVIEW.md](docs/SUBMISSION_REVIEW.md) for the latest
verification results, security findings, and submission checklist.

## Features

- Responsive chat workspace with suggested prompts, loading and error states.
- Email/password accounts with private, persistent chat history per account.
- New chats, conversation selection, titles, deletion, and a default dark theme.
- Markdown and GitHub Flavored Markdown rendering without enabling raw HTML.
- Copy response/code, retry failed messages, and regenerate the latest answer.
- Pydantic AI agent with a Google Gemini provider and bounded shared conversation
  state.
- AG-UI HTTP/SSE integration using Pydantic AI's official adapter.
- Health endpoint and sanitized API errors.

## Technology

- Frontend: React, TypeScript (strict mode), Vite, Tailwind CSS, AG-UI client,
  React Markdown.
- Backend: Python 3.11+, FastAPI, Pydantic, Pydantic AI, Uvicorn.
- Tests: pytest and httpx for backend API tests.

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the request flow, state
ownership, and project structure. See [docs/SECURITY.md](docs/SECURITY.md) for
security controls and deployment limitations.

```text
project/
├── backend/
│   ├── app/
│   │   ├── agent/          # Gemini agent and AG-UI safe event stream
│   │   ├── api/routes/     # Health and chat endpoints
│   │   ├── config/         # Environment-backed settings
│   │   ├── middleware/     # API request-size limit
│   │   ├── schemas/        # Pydantic request, response, and state models
│   │   └── services/       # One-turn chat service
│   └── tests/
├── docs/
├── frontend/
│   └── src/
│       ├── components/
│       ├── features/chat/
│       ├── hooks/
│       ├── services/
│       ├── types/
│       └── utils/
└── README.md
```

## Requirements and setup

Use Python 3.11 or newer and Node.js 20.19+ or 22.12+ (required by the installed
Vite 8 line). The backend needs a Google Gemini API key to produce real
responses. Without one, chat returns a clear configuration error; it does not
fabricate an answer.

### Backend (PowerShell)

From the project root:

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Edit `backend/.env` locally and set `GOOGLE_API_KEY` to a valid key. The SQLite
database is created at `backend/sorachat.db` by default; set
`SORACHAT_DATABASE_PATH` to choose another location. Do not put the key in
frontend variables, source files, screenshots, or commits. Then run:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend (a second PowerShell terminal)

From the project root:

```powershell
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173`. The frontend defaults to the API at
`http://127.0.0.1:8000`. The backend's default CORS origin is
`http://127.0.0.1:5173`; if the frontend uses a different origin, set
`SORACHAT_FRONTEND_ORIGIN` in `backend/.env` to that exact origin and restart
the backend.

## Environment variables

| Variable | Purpose | Default |
| --- | --- | --- |
| `GOOGLE_API_KEY` | Google Gemini credential; backend only | unset |
| `SORACHAT_ENVIRONMENT` | `development`, `test`, or `production` | `development` |
| `SORACHAT_FRONTEND_ORIGIN` | Single permitted browser origin | `http://127.0.0.1:5173` |
| `SORACHAT_DATABASE_PATH` | SQLite database file | `sorachat.db` (from `backend/`) |
| `SORACHAT_GOOGLE_MODEL` | Gemini model identifier | `gemini-3.8-flash` |
| `VITE_API_BASE_URL` | Frontend API base URL | `http://127.0.0.1:8000` |

`backend/.env.example` contains non-secret defaults. `backend/.env` is ignored;
the ignore rules also exclude SQLite files. Existing browser-local chat data is
not imported automatically into an account.

## API

Interactive FastAPI documentation is available at `http://127.0.0.1:8000/docs`
and the OpenAPI schema at `http://127.0.0.1:8000/openapi.json`.

### `GET /health`

Liveness check only; it does not verify Gemini credentials or provider health.

### `POST /api/chat`

Authenticated, stateless, one-turn API. The optional conversation ID is echoed
or generated; this endpoint does not store or retrieve conversation history.

```json
{
  "message": "Explain a Python context manager",
  "conversation_id": null
}
```

Configured responses have `response` and `conversation_id` fields. Messages are
trimmed, limited to 12,000 characters, and unknown request fields are rejected.

### `POST /api/ag-ui`

Requires a signed-in account and a conversation owned by that account. The
frontend uses Pydantic AI's AG-UI adapter and `@ag-ui/client`; it sends
thread/run IDs, client-managed user/assistant history, and typed shared state.
The backend responds with AG-UI events over Server-Sent Events. Requests are
limited to 1 MB, history to 100 messages and 120,000 total message characters,
and individual messages to 12,000 characters.

### Accounts and saved conversations

- `POST /api/auth/register` and `POST /api/auth/login` create accounts and
  issue an HttpOnly session cookie.
- `GET /api/auth/me` returns the signed-in account; `POST /api/auth/logout`
  revokes the current session.
- `GET /api/conversations`, `PUT /api/conversations/{id}`, and
  `DELETE /api/conversations/{id}` manage that account's SQLite-backed history.
- Passwords are stored as scrypt hashes. Chat content in the local SQLite file
  is not encrypted at rest.

## Testing and quality checks

```powershell
# Backend
cd backend
.\.venv\Scripts\python.exe -m pytest -q

# Frontend (from another terminal)
cd frontend
npm run build       # includes strict TypeScript project checks
npm run lint
```

The backend tests use test agents and do not call Gemini. The project does not
currently include an automated frontend test runner; browser checks are manual.

## Screenshots

No screenshots are currently checked in. Capture the welcome screen and an
active conversation after configuring Gemini before submitting visual evidence.

## Security considerations

- Gemini credentials stay in the backend environment, never in the browser.
- Markdown is rendered with React components and raw HTML is not enabled.
- CORS allows one configured origin with credentials; API inputs and request
  sizes are bounded. Sessions use HttpOnly, SameSite cookies and HTTPS-only
  Secure cookies in production mode.
- Chat history is stored in plaintext in the local SQLite file. Do not use it
  for sensitive or regulated data.
- This is a local evaluation app. It has no rate limiting, email verification,
  password recovery, or backup/retention tooling; do not expose it publicly.
- Rotate any credential previously pasted into chat or otherwise disclosed.

See [docs/SECURITY.md](docs/SECURITY.md) for the full review and limitations.

## Known limitations and future improvements

- SQLite persistence is local to this backend instance; there is no remote
  database, backup, or multi-instance coordination.
- The backend `/api/chat` endpoint is stateless; the UI uses `/api/ag-ui` with
  client-managed history and account-owned server persistence.
- Existing localStorage histories are not migrated to accounts automatically.
- The client waits for the AG-UI run to complete before adding the assistant
  message; token-by-token rendering is not implemented.
- Add rate limiting, account recovery, frontend automated tests, and operational
  monitoring before any public deployment.

  <img width="1912" height="980" alt="Screenshot 2026-11-28 155720" src="https://github.com/user-attachments/assets/0ac19ec6-f959-4f41-afa8-e364783bb207" />
  <img width="1893" height="1022" alt="Screenshot 2026-11-28 163100" src="https://github.com/user-attachments/assets/4ea47347-8ca4-494d-8ae4-fefa61ac0f51" />


## Official references

- [Pydantic AI AG-UI integration](https://pydantic.dev/docs/ai/integrations/ui/ag-ui/)
- [AG-UI shared-state example](https://dojo.ag-ui.com/pydantic-ai/feature/shared_state?view=readme)
- [Google Gemini model list](https://aistudio.google.com/docs/models)
