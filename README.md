# AI Interview Preparation & Resume Review

An interview preparation platform for freshers and job seekers. The existing Django application provides resume review, job matching, question practice, coding practice, and project-based interview preparation. The new InterviewPro foundation adds a structured five-round assessment flow for IT and Non-IT roles.

## Features

- **Auth**: register, login, logout, forgot/reset password, profile, change password
- **Dashboard**: resume score, ATS score, interview readiness, weak areas, recommendations, recent activity
- **Resume Review**: PDF/DOCX upload, text extraction, AI-backed scoring and feedback
- **Job Description Analyzer**: paste a JD, get match %, skill gaps prioritized high/medium/low
- **AI Interview Prep (legacy flow)**: configurable single-session mock interviews by role/experience/difficulty/type
- **InterviewPro five-round foundation**: mandatory resume, IT/Non-IT category, multiple role selection, five sequential rounds, 70% default pass mark, round locking, and unlimited failed-round retry records
- **Mock Interview**: question-by-question flow with per-answer AI evaluation and an improved example answer
- **Coding Practice**: beginner/intermediate/advanced problems, sandboxed Python execution
- **Project Interview Prep**: add your own projects, generate project-specific interview questions
- **Question Bank**: filterable by role, category, difficulty, interview type
- **REST API**: full DRF API mirroring the web app, token-authenticated, `{success, data, message}` envelope
- **Admin Panel**: manage all of the above with search/filter/pagination

Every AI feature works **with or without an API key** — if `ANTHROPIC_API_KEY`
isn't set, each service falls back to a deterministic (non-random) heuristic
so the app is fully demoable out of the box.

## Tech Stack

- **Backend**: Python 3.11+, Django, Django REST Framework, Django ORM
- **Database**: PostgreSQL (production) / SQLite (local dev)
- **Frontend**: React + Vite + Tailwind CSS scaffold (legacy Django templates remain available)
- **AI**: Anthropic Claude API (via `ai/services/ai_service.py`)
- **Deployment**: Gunicorn, WhiteNoise, Docker, Render, Railway

## Architecture

```
config/            Django settings, root URLs, WSGI/ASGI
accounts/          Custom User + Profile, auth flows
questions/          Category / Topic / Question bank
resumes/           Resume upload, extraction, validators
jobs/               Job description + match models/views
interviews/        Legacy sessions + five-round program/progression models
coding/             Coding problems + sandboxed execution
projects/           User projects + project-based questions
dashboard/          Aggregated analytics
api/                DRF endpoints wrapping all of the above
ai/
  services/         ai_service.py, resume_analyzer.py, job_matcher.py,
                     interview_generator.py, answer_evaluator.py,
                     project_question_generator.py
  prompts/          Reusable, structured-JSON prompt templates
templates/          Existing Django template UI
frontend/           React + Vite + Tailwind frontend scaffold
static/             Static assets
```

### Database ER Overview

```
User (accounts) ──1:1── Profile
User ──1:N── Resume ──1:1── ResumeAnalysis
User ──1:N── JobDescription ──1:N── JobMatch ──N:1── Resume
User ──1:N── InterviewSession ──1:N── InterviewQuestion ──1:1── InterviewAnswer
User ──1:N── InterviewProgram ──1:N── InterviewRoundAttempt (five ordered rounds; retries retained)
InterviewProgram ──N:1── Resume (required; owner-scoped)
                                              └N:1→ Question (bank, optional)
User ──1:N── CodingSubmission ──N:1── CodingProblem
User ──1:N── Project ──1:N── ProjectQuestion
Category ──1:N── Topic ──1:N── Question
```

### URL Structure

| Path | Purpose |
|---|---|
| `/accounts/` | register, login, logout, password reset/change, profile |
| `/questions/` | browse/filter the question bank |
| `/resumes/` | upload, list, analysis detail |
| `/jobs/` | JD analyzer, match list/detail |
| `/interviews/` | legacy single-session interview pages |
| `/api/v1/interviews/programs/` | five-round interview programs and progression API |
| `/coding/` | problem list/detail, editor, submissions |
| `/projects/` | project CRUD, generated questions |
| `/api/v1/` | full REST API (see below) |
| `/admin/` | Django admin |

### API Endpoints (`/api/v1/`)

All endpoints require `Authorization: Token <key>` and return
`{"success": bool, "data": ..., "message": str}`.

| Method | Path | Description |
|---|---|---|
| GET | `/questions/` | List/filter question bank (`?role=&difficulty=&type=`) |
| GET/POST | `/resumes/` | List own resumes / upload + analyze a new one |
| GET | `/resumes/{id}/` | Resume detail with analysis |
| GET/POST | `/jobs/matches/` | List own matches / run a new JD match |
| GET/POST | `/interviews/programs/` | List own five-round programs / create one (requires owned resume and selected roles) |
| POST | `/interviews/programs/{id}/rounds/{round_id}/start/` | Start the currently unlocked round |
| POST | `/interviews/programs/{id}/rounds/{round_id}/retry/` | Create a fresh attempt after a failed round (unlimited retries) |
| GET/POST | `/interviews/sessions/` | Legacy single-session interviews / start a session |
| POST | `/interviews/sessions/{id}/answer/` | Submit an answer, get evaluation + next question |
| GET | `/coding/problems/` | List coding problems |
| GET/POST | `/coding/submissions/` | List own submissions / submit code |
| GET/POST | `/projects/` | List/create own projects |
| POST | `/projects/{id}/generate-questions/` | Generate project-specific questions |
| GET | `/dashboard/summary/` | Aggregated dashboard stats |

Get a token: `python manage.py drf_create_token <username>` or via
`rest_framework.authtoken.models.Token.objects.create(user=...)`.

## Installation

```bash
git clone <your-repo-url>
cd interviewprep
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

## Environment Variables

See `.env.example` for the full list. Key ones:

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Required in production |
| `DJANGO_DEBUG` | `True` for local dev, `False` in production |
| `USE_POSTGRES` | `False` uses SQLite (default, zero setup) |
| `ANTHROPIC_API_KEY` | Enables real AI features; app works without it (fallback mode) |
| `RESUME_MAX_UPLOAD_SIZE_MB` | Resume upload size limit (default 5) |
| `CODE_EXECUTION_TIMEOUT_SECONDS` | Sandboxed code execution timeout (default 5) |

## Database Setup

SQLite (default, no setup needed):
```bash
python manage.py migrate
```

PostgreSQL:
```bash
# set USE_POSTGRES=True and DB_* vars in .env, then:
python manage.py migrate
```

## Seed Data

```bash
python manage.py seed_questions          # Python/Django/SQL/HR question bank
python manage.py seed_coding_problems    # beginner/intermediate/advanced coding problems
python manage.py createsuperuser         # admin access
```

## AI API Setup

Get an API key from [console.anthropic.com](https://console.anthropic.com),
set `ANTHROPIC_API_KEY` in `.env`. Without a key, every AI feature (resume
analysis, job matching, question generation, answer evaluation) automatically
uses a built-in heuristic fallback — the app is fully usable either way.

## Running Locally

```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000` for the existing Django app or `http://127.0.0.1:5173` for the React foundation preview.

For the React frontend outside Docker: `cd frontend`, `npm install`, then `npm run dev`. The Vite proxy forwards `/api` requests to Django at `http://127.0.0.1:8000`.

## Testing

```bash
python manage.py test accounts questions resumes jobs interviews coding projects dashboard api
```

The test suite covers models, validators, sandboxed code execution security, AI service fallbacks, ownership/IDOR protection, the legacy REST API, and the new five-round progression rules. Run it locally after installing the requirements.

## Deployment

### Render
Push to a repo, connect it in the Render dashboard — `render.yaml` defines
the web service and managed Postgres database. Set `ANTHROPIC_API_KEY`
manually in the Render dashboard (marked `sync: false` in the blueprint).

### Railway
Connect the repo — `railway.json` defines the build/start commands. Add a
Postgres plugin and set the `DB_*` / `ANTHROPIC_API_KEY` environment variables.

### Docker
```bash
docker compose up --build
```
Runs Django, React/Vite, and a local Postgres instance. See `Dockerfile` for a
standalone production image (Gunicorn, non-root user, migrations on start).

### Manual / any host
```bash
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate
gunicorn config.wsgi:application --bind 0.0.0.0:$PORT
```

Set `DJANGO_DEBUG=False`, a real `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`,
and the `DJANGO_SECURE_SSL_REDIRECT` / `*_COOKIE_SECURE` flags to `True`
behind HTTPS. `python manage.py check --deploy` should report no issues.

## Security

- CSRF protection on all forms; CSRF-trusted origins configurable via env
- Session/CSRF cookies: HttpOnly, SameSite=Lax, Secure in production, HSTS in production
- Passwords hashed via Django's built-in hashers; standard password validators enabled
- Resume uploads: extension allowlist, size limit, **content-sniffing** (rejects a
  renamed executable claiming to be a PDF/DOCX), dangerous-extension blocklist
- Coding sandbox: AST-based static check blocking dangerous imports/builtins
  (`os`, `subprocess`, `socket`, `eval`, `exec`, `open`, etc.), CPU/memory/file-descriptor
  resource limits, execution timeout — code never runs directly inside the Django process
- Ownership enforced at the queryset level throughout (resumes, job matches,
  interview sessions, projects, coding submissions) — verified by tests
- `ANTHROPIC_API_KEY` and all secrets read from environment variables only, never hardcoded
- `manage.py check --deploy` passes cleanly

## CI

`.github/workflows/ci.yml` runs the full test suite plus the deployment
checklist against Postgres on every push/PR to `main`.

## Future Improvements

- Real-time (WebSocket) mock interview experience
- Voice-based mock interview input
- Richer coding-problem test generation (property-based tests)
- Resume-vs-JD diff view with inline highlighting
- Team/cohort mode for bootcamps

## Phase 2 — AI interview engine

See [`docs/PHASE2_AI_ENGINE.md`](docs/PHASE2_AI_ENGINE.md) for the five-round question-generation and answer-evaluation API, question-count defaults, fallback behavior, and current scope boundaries. Set `ANTHROPIC_API_KEY` in your local `.env` to enable live AI; without it, the local question bank and heuristic evaluator keep the workflow usable.

## Phase 3 — Candidate workspace

The React + Vite frontend now provides a candidate workspace connected to the existing `/api/v1/` endpoints:

- Dashboard metrics and recent interview programs.
- Create a five-round program with IT / Non-IT category, multiple roles, experience, difficulty, and a required PDF/DOCX resume.
- View round progression, attempt history, locked rounds, pass/fail scores, and unlimited retries.
- Answer generated questions, request browser speech playback, and dictate answers where the browser supports Web Speech recognition.
- Review per-answer evaluation feedback and the final five-round report; print or save it from the browser.
- Browse coding problems, edit Python solutions, submit them to the existing test-case runner, and review submission history.

### Run the React workspace locally

Start Django in one terminal:

```bash
python manage.py migrate
python manage.py runserver
```

Start the frontend in another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The Vite development proxy forwards `/api`, `/accounts`, and `/media` to Django on `http://127.0.0.1:8000`. Sign in through the Account link if the API reports an expired session, then return to the dashboard and refresh.

Set `VITE_API_PROXY_TARGET` if Django runs on a different host or port. For a separate production frontend origin, configure Django's CSRF trusted origins and an appropriate authenticated deployment strategy; this development proxy is not a production hosting configuration.

**Voice note:** voice input and question playback use browser-native Web Speech APIs. Availability and language accuracy depend on the browser and operating system. No live video avatar, telephony, or real-time WebRTC interviewer is included in this phase.

**Code-execution security note:** the UI calls the repository's existing Python test-case runner. Its current static checks and subprocess limits are useful for local practice but are not a hardened multi-tenant hostile-code sandbox. Do not expose it publicly without container/OS-level isolation, resource quotas, network denial, and operational monitoring.

---

## Phase 4 — production hardening and deployment

Phase 4 connects the compiled React application to the Django production entry point, adds deployment checks, and makes the local Python code runner opt-in outside development.

### Run locally with Docker Compose

```bash
docker compose up --build
```

- React development UI: `http://localhost:5173`
- Django API and legacy pages: `http://localhost:8000`
- PostgreSQL: `localhost:5432`

The Compose credentials and Django secret are development-only. Do not expose this Compose setup directly to the public internet.

### Production Docker deployment

The Dockerfile builds the React/Vite app, copies the compiled assets into Django static files, installs Python dependencies, and starts Gunicorn after migrations and `collectstatic`.

Set these environment variables in the hosting provider:

```env
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=<unique-random-secret-at-least-40-characters>
DJANGO_ALLOWED_HOSTS=<your-domain>
DJANGO_CSRF_TRUSTED_ORIGINS=https://<your-domain>
DJANGO_SECURE_SSL_REDIRECT=True
DJANGO_SESSION_COOKIE_SECURE=True
DJANGO_CSRF_COOKIE_SECURE=True
USE_POSTGRES=True
DB_NAME=<database-name>
DB_USER=<database-user>
DB_PASSWORD=<database-password>
DB_HOST=<database-host>
DB_PORT=5432
CODE_EXECUTION_ENABLED=False
```

Never commit `.env`, production credentials, database dumps, uploaded resumes, or API keys. Use the host's secret/environment-variable manager.

### Security and deployment limitations

- The in-process Python runner is a practice-only convenience protected by static checks and resource limits; those checks are **not** a security boundary against hostile code. It is disabled by default when `DJANGO_DEBUG=False`. Keep it disabled in public deployments until a dedicated isolated execution service/container is implemented and reviewed.
- Resume files currently use Django's local filesystem storage. A production deployment must attach persistent storage or configure private object storage (with access-controlled downloads and retention/deletion policies). Ephemeral container filesystems can lose uploaded resumes on redeploy/restart.
- Configure a real transactional email provider before enabling password-reset workflows for external users. The console email backend is intended for local development.
- Configure backups, monitoring, database connection limits, and an appropriate paid/persistent database plan before production use.
- The current voice experience uses browser speech APIs; it is not a real-time WebRTC interviewer or avatar.

### Verification commands

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test accounts questions resumes jobs interviews coding projects dashboard api --verbosity 2
python manage.py check --deploy
cd frontend && npm install && npm run build
```

`check --deploy` is expected to report configuration warnings if you run it without the HTTPS/host/security environment variables shown above. CI runs the React build, Django tests against PostgreSQL, and the deployment checklist.
