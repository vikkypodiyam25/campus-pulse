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
- Student dashboard, issue search/filter/pagination, issue submission, comments, upvotes, status history, and abuse reports.
- Campus admin issue queue with status and priority updates.
- Organization admin dashboard with account, issue, and pending-report counts.
- Organization admin campus creation and updates.
- Organization admin moderation and escalation for pending reports.

New students can link their account once to an existing active campus from the report setup page. An organization administrator must add the campus first. The API does not support changing an existing campus assignment.
