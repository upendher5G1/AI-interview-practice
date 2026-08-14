# AI Interview Preparation & Resume Review

A production-oriented Django web application that helps freshers and job seekers
prepare for Python / Django / Backend / Full Stack Developer interviews: resume
review with ATS scoring, job-description matching, AI-driven mock interviews,
a coding practice sandbox, and project-based interview question generation.

## Features

- **Auth**: register, login, logout, forgot/reset password, profile, change password
- **Dashboard**: resume score, ATS score, interview readiness, weak areas, recommendations, recent activity
- **Resume Review**: PDF/DOCX upload, text extraction, AI-backed scoring and feedback
- **Job Description Analyzer**: paste a JD, get match %, skill gaps prioritized high/medium/low
- **AI Interview Prep**: configurable mock interviews by role/experience/difficulty/type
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
- **Frontend**: HTML5, Bootstrap 5, vanilla JS
- **AI**: Anthropic Claude API (via `ai/services/ai_service.py`)
- **Deployment**: Gunicorn, WhiteNoise, Docker, Render, Railway

## Architecture

```
config/            Django settings, root URLs, WSGI/ASGI
accounts/          Custom User + Profile, auth flows
questions/          Category / Topic / Question bank
resumes/           Resume upload, extraction, validators
jobs/               Job description + match models/views
interviews/        Mock interview session flow
coding/             Coding problems + sandboxed execution
projects/           User projects + project-based questions
dashboard/          Aggregated analytics
api/                DRF endpoints wrapping all of the above
ai/
  services/         ai_service.py, resume_analyzer.py, job_matcher.py,
                     interview_generator.py, answer_evaluator.py,
                     project_question_generator.py
  prompts/          Reusable, structured-JSON prompt templates
templates/          One directory per app, plus base.html
static/             Static assets
```

### Database ER Overview

```
User (accounts) ──1:1── Profile
User ──1:N── Resume ──1:1── ResumeAnalysis
User ──1:N── JobDescription ──1:N── JobMatch ──N:1── Resume
User ──1:N── InterviewSession ──1:N── InterviewQuestion ──1:1── InterviewAnswer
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
| `/interviews/` | start/list mock interview sessions, live session view |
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
| GET/POST | `/interviews/sessions/` | List own sessions / start a new one |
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

Visit `http://127.0.0.1:8000`.

## Testing

```bash
python manage.py test accounts questions resumes jobs interviews coding projects dashboard api
```

106 tests covering models, validators, sandboxed code execution security,
AI service fallbacks, ownership/IDOR protection, and the full REST API.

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
Runs the app plus a local Postgres instance. See `Dockerfile` for a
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
