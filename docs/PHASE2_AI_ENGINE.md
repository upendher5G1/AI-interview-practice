# Phase 2 — AI Interview Engine

## What was added

- AI-assisted question generation using the existing Anthropic service wrapper.
- A deterministic local question bank fallback, so interview practice still works without an API key.
- Resume text, selected roles, experience level, difficulty, round type, and prior questions are passed as generation context.
- Questions and answers are persisted per round attempt. Failed attempts remain available in history and retries receive a new question set.
- AI/heuristic answer evaluation returns an overall score, communication, technical, confidence and structure scores, strengths, corrections, missing points, an improved answer, and a follow-up question.
- A round score is calculated as the average answer score converted from 0–10 to 0–100. The existing progression service applies the configured passing threshold and unlocks the next round only on a pass.
- Every question must be answered before a round can be completed.

## Question counts

The engine currently chooses the minimum count in each approved range:

| Round | Allowed range | Current default |
|---|---:|---:|
| Resume | 5–10 | 5 |
| Technical | 10–20 | 10 |
| Coding | 5–10 | 5 |
| HR | 10–25 | 10 |
| Manager | 10–20 | 10 |

## API

All routes require an authenticated user and are under `/api/v1/interviews/programs/`.

- `POST /` — create a program (requires `resume_id`, `job_category`, `selected_roles`, `experience_level`; optional `difficulty`, `passing_score`).
- `POST /{program_id}/rounds/{round_id}/start/` — start an available attempt and generate its questions.
- `GET /{program_id}/rounds/{round_id}/questions/` — retrieve that attempt's questions and answer state.
- `POST /{program_id}/rounds/{round_id}/questions/{question_id}/answer/` — submit `{ "answer_text": "..." }` and receive feedback.
- `POST /{program_id}/rounds/{round_id}/complete/` — calculate the round score and pass/fail result after every question has been answered.
- `POST /{program_id}/rounds/{round_id}/retry/` — create a fresh attempt after a failure.
- `GET /{program_id}/report/` — retrieve the final five-round report after the program is completed.

## AI configuration

Set `ANTHROPIC_API_KEY` in `.env` to enable live generation and evaluation. Without it, local question prompts and heuristic evaluation are used. API-key values must never be committed to source control.

## Current scope boundary

The Coding round currently presents coding/problem-solving prompts and evaluates the candidate's submitted explanation or text response. Coding submissions receive AI/static review in this phase, but are not executed. A dedicated in-browser editor, language selection, test-case execution and secure isolated runner are planned for Phase 3. Voice/video and live avatar features are also not part of Phase 2.
