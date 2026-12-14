# Campus Pulse frontend

The frontend is a responsive HTML/CSS/JavaScript app. Student and administrator screens use the live FastAPI API. Pages that still need backend support are clearly marked instead of showing made-up data.

## Run locally

1. Start the API from `backend/` with `uvicorn app.main:app --reload --host 127.0.0.1 --port 8010`.
2. In another terminal, serve this directory on the port allowed by the API CORS settings:

   ```powershell
   cd frontend
   python -m http.server 5173
   ```

3. Open `http://localhost:5173`.

The API defaults to `http://127.0.0.1:8010`. To use another API origin, define `window.CAMPUS_PULSE_API_URL` before `js/main.js` loads on the page.

## Available flows

- Account registration and login, with the authenticated profile read from the API.
- Student dashboard, issue search/filter/pagination, campus-scoped issue submission, public comments, upvotes, status history, and issue/comment abuse reports.
- Campus admin issue queue with scoped status updates, resolution notes, priorities, internal staff notes, and duplicate merging.
- Organization admin dashboard with account, issue, and pending-report counts.
- Organization admin campus creation and updates.
- Organization admin moderation, anonymous reporter reveal after an abuse report, automatic overdue escalations, and weekly campus reports.

Issue status steps, resolution and reopen windows, daily issue limits, first-response targets, weighted priority scores, and campus/organization visibility are enforced by the API. Run `python -m alembic upgrade head` from `backend/` after configuring the database to apply the current schema.

New students can link their account once to an existing active campus from the report setup page. An organization administrator must add the campus first. The API does not support changing an existing campus assignment.
