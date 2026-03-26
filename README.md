# Student Performance Checker

Lightweight online exam platform built with FastAPI and React. Teachers create timed tests, share unique links, and review results. Students open an exam link, enter fullscreen mode, and get warned or failed after repeated browser violations such as tab switches or fullscreen exits.

## Stack

- Backend: FastAPI, SQLAlchemy async ORM, PostgreSQL, Alembic, JWT auth, slowapi rate limiting
- Frontend: React 19, TypeScript, Vite, Axios
- Testing: pytest + httpx
- Deployment: Dockerfiles for backend/frontend and `docker-compose.yml`

## Features

- Teacher registration and JWT login
- Teacher and admin registration with JWT login
- Test creation, listing, editing, deletion, and import preview
- Unique public exam links with active time windows
- Teacher groups with weekly schedule + start/end date windows
- Server-side grading for multiple-choice questions
- Topic-aware analytics for teachers across students, tests, and weak/strong areas
- Admin dashboard for users, teachers, students, and overall test activity
- Automatic question import from TXT, DOCX, PDF, and image OCR
- Import parser supports answer keys at the end (e.g. `Javoblar kaliti` / `Answer Key`)
- Manual question builder with optional image attachments per question
- Light/Dark mode toggle and responsive dashboard layout
- Browser-based proctoring hooks:
  - fullscreen enforcement
  - tab visibility detection
  - focus-loss detection
  - warning counter with forced fail after the configured threshold
  - disabled context menu and copy/cut/paste during the exam
- Teacher dashboard with recent results
- Alembic migration baseline

## Project Structure

```text
backend/
  app/
  alembic/
  tests/
frontend/
  src/
docker-compose.yml
README.md
```

## Local Development

### 1. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Update `backend/.env` if your PostgreSQL credentials differ, then run migrations:

```bash
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
copy .env.example .env
npm.cmd run dev
```

The Vite dev server is configured for `http://localhost:3000`.

## Running Tests

```bash
cd backend
pytest
```

The test suite uses in-memory SQLite with async SQLAlchemy and overrides the production database dependency.

## Docker

From the repository root:

```bash
copy .env.example .env
docker compose run --rm backend python -m alembic upgrade head
docker compose up --build
```

Services:

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`
- PostgreSQL: `localhost:5432`

## OCR Production Notes

For image import OCR to work reliably in production:

1. Keep `OCR_PROVIDER=tesseract`.
2. Ensure Tesseract runtime exists in the server/container.
3. Set `TESSERACT_CMD` when binary path is non-standard.

This project's backend Docker image already installs Tesseract (`tesseract-ocr` + `tesseract-ocr-eng`) and compose sets:

- `OCR_PROVIDER=tesseract`
- `TESSERACT_CMD=/usr/bin/tesseract`

On Windows host (non-Docker), install Tesseract manually and set in `backend/.env`:

```env
OCR_PROVIDER=tesseract
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
OCR_LANGUAGE=eng
```

## API Overview

- `POST /auth/register`
- `POST /auth/login`
- `GET /tests`
- `POST /tests`
- `GET /tests/{id}`
- `PUT /tests/{id}`
- `DELETE /tests/{id}`
- `GET /results`
- `GET /results/analytics`
- `GET /groups`
- `POST /groups`
- `PUT /groups/{id}`
- `DELETE /groups/{id}`
- `GET /admin/overview`
- `GET /test/{link_uuid}`
- `POST /submit/{test_id}`
- `GET /health/ocr`

## Notes

- Browser monitoring is intentionally lightweight. It does not prevent external devices or second screens.
- The React exam page includes a marked extension point for webcam access and future TensorFlow.js or OpenCV-based proctoring.
- Scoring is percentage-based, and the default pass threshold is `60%`.
