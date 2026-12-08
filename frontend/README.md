# Campus Pulse frontend

The frontend is a static, responsive HTML/CSS/JavaScript app. Student flows and campus issue management use the live FastAPI API; admin sections without a backend endpoint are labelled rather than populated with demo data.

## Run locally

1. Start the API from `backend/` with `uvicorn app.main:app --reload`.
2. In another terminal, serve this directory on the port allowed by the API CORS settings:

   ```powershell
   cd frontend
   python -m http.server 5173
   ```

3. Open `http://localhost:5173`.

The API defaults to `http://localhost:8000`. To use another API origin, define `window.CAMPUS_PULSE_API_URL` before `js/main.js` loads on the page.

## Available flows

- Account registration and login, with the authenticated profile read from the API.
- Student dashboard, issue search/filter/pagination, issue submission, comments, upvotes, status history, and abuse reports.
- Campus admin issue queue with status and priority updates.
- Organization admin campus listing.

Newly registered users are not assigned a campus by the current registration API. A campus administrator must link the account before the user can submit an issue.
The current campus create/update endpoints do not enforce authentication or organization-admin permissions, so campus editing is intentionally not exposed in the UI until the backend protects those operations.
