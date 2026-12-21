# InterviewPro — Phase 1 Foundation

## What Phase 1 adds

- A separate `frontend/` React + Vite + Tailwind CSS scaffold. The existing Django templates remain in place during the migration.
- `InterviewProgram`, the parent record for a candidate's complete five-round interview.
- `InterviewRoundAttempt`, which stores each round's state, score, question count, timestamps, and attempt number.
- IT and Non-IT role categories with multi-role selection.
- Mandatory ownership-checked resume selection when creating a program.
- A configurable passing score (default: 70%).
- Transactional progression services: round 1 starts available, later rounds start locked, a pass unlocks only the next round, a failure keeps later rounds locked, and retries create new attempt records without an attempt limit.
- Candidate-scoped DRF endpoints and admin views.

## Round order and question ranges

| Round | Type | Questions |
|---|---|---:|
| 1 | Resume | 5–10 |
| 2 | Technical | 10–20 |
| 3 | Coding | 5–10 |
| 4 | HR | 10–25 |
| 5 | Manager | 10–20 |

The ranges are defined in `interviews/services/progression.py`; question generation and scoring are wired in Phase 2.

## API

All endpoints require the existing DRF token authentication.

- `GET /api/v1/interviews/programs/` — list the signed-in candidate's programs.
- `POST /api/v1/interviews/programs/` — create a program. Example JSON:

```json
{
  "resume_id": 12,
  "job_category": "it",
  "selected_roles": ["python_developer", "backend_developer"],
  "experience_level": "fresher",
  "difficulty": "medium",
  "passing_score": 70
}
```

- `GET /api/v1/interviews/programs/{program_id}/` — retrieve the program and round attempts.
- `POST /api/v1/interviews/programs/{program_id}/rounds/{attempt_id}/start/` — start an available round.
- `POST /api/v1/interviews/programs/{program_id}/rounds/{attempt_id}/retry/` — create a new attempt after failure.

The Phase 2 answer submission flow will call `complete_round()` after scoring. That service is already responsible for recording pass/fail, unlocking the next round, and marking the program complete after round 5.

## Run locally

Backend (existing instructions):

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

React frontend:

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. Vite proxies `/api` to Django at `http://127.0.0.1:8000` by default.

Docker Compose now starts PostgreSQL, Django, and the Vite frontend:

```bash
docker compose up --build
```

## Phase 1 boundaries

The five-round database model and progression rules are in place. The legacy single-session interview flow remains available and has not been removed. Resume/technical/coding/HR/manager question generation, per-round scoring integration, and the full candidate dashboard are Phase 2 and Phase 3 work respectively.
