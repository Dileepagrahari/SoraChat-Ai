# SoraChat AI submission review

**Review date:** 2026-11-28  
**Scope:** Local code, security, API, frontend, AG-UI, and available automated
checks. This is not a production security certification.

## Executive summary

The project builds, lints, and passes its backend test suite. A real request
through the browser reached the configured Gemini provider and returned a
response over the official AG-UI Server-Sent Events flow, including a shared
state snapshot. The application is a functional local submission baseline, but
a live demo is conditional on validating one material caveat: this live
response took about **4 minutes 19 seconds**. That latency needs investigation
before describing the app as responsive.

No critical code or security issue was found in the reviewed scope. This
workspace has no Git metadata, so tracked/staged files and repository history
could not be verified. The optional full dependency vulnerability audit was
declined and was not run.

## Project and architecture

SoraChat AI is a developer-oriented chat UI. React and TypeScript manage
conversations in the browser; FastAPI validates requests and hosts a Pydantic AI
agent configured with Google's Gemini provider. Conversation history remains
in validated browser `localStorage`; there is no server-side database.

Frontend responsibilities are separated into components, the chat feature,
hooks, service modules, types, and utilities. Backend responsibilities are
separated into API routes, Pydantic schemas, settings, middleware, services,
and agent logic.

**Technologies:** React, TypeScript strict mode, Vite, Tailwind CSS,
`@ag-ui/client`, React Markdown, Python 3.11+, FastAPI, Pydantic, Pydantic AI,
Uvicorn, pytest, and httpx.

Implemented user-facing behavior includes new chats, conversation selection,
titles, deletion, browser-local history, Markdown/code rendering, copy and
regenerate controls, loading and error UI, and bounded message submission.

## AG-UI status

AG-UI is implemented using Pydantic AI's official `AGUIAdapter` and the
frontend's `HttpAgent`; this is not a custom protocol. The backend validates
the thread UUID and supplied shared state, then streams AG-UI SSE events.
Shared state tracks the conversation ID, turn count, and response style.

The live browser request returned `RUN_STARTED`, text and tool-call events,
`STATE_SNAPSHOT` with `turn_count: 1`, and `RUN_FINISHED` with a successful
outcome. The UI currently displays the completed response rather than rendering
text deltas token by token.

## Verification actually performed

| Check | Result |
| --- | --- |
| `cd frontend; npm run build` | Passed. `tsc -b` and Vite production build succeeded; 660 modules transformed. |
| `cd frontend; npm run lint` | Passed. `oxlint` exited successfully. |
| `cd backend; .\.venv\Scripts\python.exe -m pytest -q` | Passed: **20 passed in 3.46s**. |
| `GET /health` on local backend port 8001 | Passed: HTTP response `{"status":"ok"}`. |
| Local frontend on port 5181 | Passed: Vite served the application. |
| Real browser-to-Gemini request | Passed: the assistant returned `connection verified.` through AG-UI SSE; response and state snapshot were observed. No credential was printed or sent to the frontend. |
| Conversation persistence and selection | Passed: the review-created conversation survived reload and selection. An existing conversation was also opened without editing it. |
| New chat and deletion | Passed: New chat returned to the empty welcome state. The review-created conversation was deleted; existing conversations were left untouched. |
| Empty input and loading | Passed: the send control was disabled for empty input and while the live request was pending. |
| Mobile layout | Passed at a 390px viewport: mobile navigation opened, and document width remained 390px with no horizontal overflow. |
| Markdown safety spot check | Passed: an existing test conversation's script sample did not create its expected `window` global. Raw HTML is not enabled in the renderer. |
| Browser console | No error-level messages observed during the live request. |

Backend tests use test agents; they do not call Gemini. The browser check above
is the separate real-provider check. Provider-error sanitization is covered by
backend tests, but a live provider outage was not simulated in the browser.
There is no automated frontend test runner in the project.

## Security review findings

- Provider credentials are backend-only settings (`SecretStr`); the frontend
  does not receive the key. A local key was configured for the successful live
  request, but its value was not inspected or disclosed.
- Root and backend ignore rules exclude `.env`; `.env.example` contains
  non-secret defaults. Since the workspace is not a Git repository, ignore
  behavior against tracked files could not be verified.
- CORS is restricted to the configured frontend origin, without credentials.
- API request bodies, messages, message history, and shared state have size and
  shape checks. Provider errors are sanitized; request content and provider
  messages are not logged by the agent error handler.
- Markdown rendering does not enable raw HTML. Browser-local conversation
  content is plaintext in `localStorage`.
- There is no authentication or rate limiting. Do not expose this backend
  publicly; reachable callers could consume provider quota.
- The full dependency advisory scan was not run because it was declined. No
  claim is made that dependencies are vulnerability-free.
- No Git history, staged changes, or tracked-secret status could be reviewed
  because this workspace has no Git metadata.

See [SECURITY.md](SECURITY.md) for additional deployment guidance.

## Remaining risks and limitations

1. **High-priority demo risk — observed provider latency.** The successful
   Gemini run took about 4 minutes 19 seconds from `RUN_STARTED` to
   `RUN_FINISHED`, based on the SSE event timestamps. The UI remained in its
   loading state during that time. The review did not establish whether the
   delay came from provider latency, model/tool-call behavior, quota, or the
   local network, so no speculative timeout or model change was made. Verify
   latency with the intended demo environment before submission; investigate
   provider/model settings if it recurs.
2. No authentication, rate limiting, server-side persistence, or
   cross-device conversation sync.
3. Browser `localStorage` is not encrypted and is available to same-origin
   scripts.
4. No frontend automated tests or full dependency vulnerability report.
5. No screenshots are checked into the workspace.

## Manual checklist before submission

- [ ] Run the app from a clean terminal and confirm the configured local
  frontend origin matches backend CORS.
- [ ] Confirm `backend/.env` contains a valid key locally; never include it in
  source, screenshots, frontend variables, reports, or commits.
- [ ] Send a short live prompt early enough to account for provider latency.
- [ ] Demonstrate new chat, selecting an existing conversation, persisted
  history, deletion, empty input, and error/loading states.
- [ ] Capture welcome and active-chat screenshots if the assignment requires
  visual evidence; inspect them for secrets or sensitive conversation text.
- [ ] In the actual Git repository, review `git status`, ignored `.env` files,
  staged contents, and secret-scanning results before submission.
- [ ] Run a dependency advisory scan if the submission process permits it.

## Run locally

The default commands and environment setup are in the root [README](../README.md).
During this review, ports 8000 and 5173 were already occupied, so the existing
listeners were left untouched. The verified review instances used:

**Backend terminal**, from the project root:

```powershell
cd backend
$env:SORACHAT_FRONTEND_ORIGIN = "http://127.0.0.1:5181"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

**Frontend terminal**, from the project root:

```powershell
cd frontend
$env:VITE_API_BASE_URL = "http://127.0.0.1:8001"
npm run dev -- --host 127.0.0.1 --port 5181
```

Open `http://127.0.0.1:5181`. Keep the Gemini key in `backend/.env`; do not
place it in a `VITE_*` variable.

## Interview topics to prepare

- Why the UI owns history for this phase, and what would change for
  authenticated, multi-device persistence.
- How `useChat` associates request/error state with a conversation and
  prevents duplicate submissions.
- How AG-UI `HttpAgent`, Pydantic AI's `AGUIAdapter`, SSE events, and
  `StateDeps`/`STATE_SNAPSHOT` fit together.
- Why client-provided history and shared state are validated but remain
  untrusted.
- How CORS, Pydantic validation, request-size limits, sanitized errors, and
  backend-only secrets reduce risk—and what they do not protect against.
- Why the app is not production-ready without authentication, rate limits,
  monitoring, data-retention decisions, and dependency scanning.
- What caused the measured provider latency and how to measure it without
  exposing prompts or credentials.
