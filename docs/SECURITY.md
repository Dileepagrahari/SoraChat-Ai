# Security review and deployment guidance

## Scope and review date

Review performed on 2026-11-28 against the current frontend, backend, settings,
and tests. This is a local-development/internship application, not a
production-readiness certification. A full third-party dependency vulnerability
audit was not run.

## Current controls

### Secrets

- `GOOGLE_API_KEY` is read by the backend settings layer and represented as a
  Pydantic `SecretStr`.
- The frontend does not contain or receive the provider key.
- The root and backend ignore rules exclude `.env`; `.env.example` is safe to
  include because it contains no credential value.
- Do not paste credentials into source, browser build variables, logs, reports,
  screenshots, or commits. Rotate any key previously disclosed.

### Browser and API boundaries

- CORS permits one configured origin and credentials for the session cookie.
- Accounts use scrypt password hashes. Session tokens are random, stored only as
  hashes in SQLite, and sent in HttpOnly, SameSite=Strict cookies. Secure
  cookies are enabled when `SORACHAT_ENVIRONMENT=production`.
- Chat payloads are validated with Pydantic; extra fields are rejected on the
  non-streaming request schema.
- `/api/` request bodies are capped at 1 MB, including streamed/chunked bodies.
  Chat messages are bounded to 12,000 characters; AG-UI history is bounded to
  100 messages and 120,000 combined message characters.
- AG-UI shared state is Pydantic-validated and its conversation UUID must match
  the thread ID.
- Provider failures return generic messages. Logs record exception types, not
  request bodies or provider messages.

### Rendering and persistence

- Markdown uses `react-markdown` and `remark-gfm`; raw HTML is not enabled.
- Conversation history is persisted in per-account SQLite records and is not
  encrypted at rest. The database file is excluded by ignore rules but should
  still be protected and backed up according to the operator's retention needs.
- The browser sends the current bounded history to the AG-UI endpoint. The API
  requires an authenticated session and verifies ownership of the thread before
  running the agent.

## Findings and limitations

1. **Local-development authentication only.** Email/password accounts use
   hashed passwords and revocable sessions, but there is no email verification,
   password recovery, rate limiting, or abuse monitoring. Keep the backend bound
   to localhost; do not expose it publicly without a production identity and
   operational controls.
2. **SQLite data is plaintext.** Conversation content is not encrypted at rest.
   Protect the database file and backups, define retention, and avoid sensitive
   or regulated data.
3. **Client-submitted history.** The browser supplies bounded history and state
   for each AG-UI run. The server validates the request and verifies thread
   ownership, but history content itself remains client-editable.
4. **Legacy history is not migrated.** Existing localStorage chats are not
   automatically assigned to a new account to avoid importing one user's data
   into another account.
5. **No dependency advisory report.** The user declined the optional full
   dependency scan for this review. No claim is made that dependencies are
   vulnerability-free.
6. **No repository metadata.** This workspace has no Git repository metadata,
   so tracked/staged status and repository history could not be inspected.
   The ignore rules were reviewed in the filesystem.

## Safe local setup

1. Keep the API bound to `127.0.0.1`.
2. Store the key in `backend/.env`; never use a `VITE_*` variable for it.
3. Configure the exact local frontend origin in `SORACHAT_FRONTEND_ORIGIN`.
4. Keep the SQLite database and its backups private; do not commit them.
5. Do not commit `.env`; review staged files and secret-scanning results when
   preparing the actual Git repository.
6. Rotate a key if it has been pasted into a chat, exposed in logs, or committed.

## Before any public deployment

- Add per-user rate limits, request quotas, and provider spend controls.
- Add database backups, retention/deletion policy, and a production database
  deployment strategy.
- Require HTTPS and production-safe secret storage/rotation.
- Add structured observability without logging prompts or credentials.
- Run a full dependency advisory scan and secret scan in the actual repository.
