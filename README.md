# Campus Pulse

Campus Pulse is a campus issue reporting and tracking project with a static HTML frontend and a FastAPI backend.

## Project layout

- `frontend/`: entry, login, and registration pages, role pages, styles, and scripts.
- `backend/app/`: FastAPI application, API, core settings/security, database, models, schemas, and services.
- `backend/tests/`: backend test suite.
- `docs/TEAM_TASKS.md`: 4-member work split, responsibilities, handoffs, and suggested implementation order.

## Run the backend

From `backend/`, configure `DATABASE_URL` and `SECRET_KEY` in `.env`, install `requirements.txt`, then run `uvicorn app.main:app --reload`.

## Frontend status

The frontend contains the landing page and the role pages currently available in `frontend/pages/`.
