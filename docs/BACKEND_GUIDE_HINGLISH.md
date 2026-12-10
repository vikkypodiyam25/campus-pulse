# Campus Pulse Backend Guide

## Backend kaise chalta hai, code me kya use hua hai, aur request ka safar kya hai

Yeh guide repository ke backend code ko seedhi Hinglish me samjhati hai. Isme database, authentication, role permissions, issue workflow, API routes, migrations, aur local run commands cover hain. Code paths par links diye gaye hain taaki aap explanation ke saath original implementation bhi khol sako.

**Code review date:** 9 December 2026  
**Backend entry point:** [`backend/app/main.py`](../backend/app/main.py)

---

## 1. Pehle ek minute me samjho

Campus Pulse me teen main parts hain:

| Part | Kya karta hai |
|---|---|
| Frontend | Browser me HTML, CSS aur JavaScript page dikhata hai. User form bhar kar API ko request bhejta hai. |
| FastAPI backend | Login, validation, permissions aur application rules chalata hai. Database se padhne/likhne ke baad JSON response deta hai. |
| PostgreSQL database | Accounts, campuses, reports aur unki activity ko persistently store karta hai. |

```text
Browser page
   │  HTTP request + JSON + (protected request me Bearer token)
   ▼
FastAPI route  ──► Auth dependency / Pydantic validation
   │
   ▼
Service layer (rules + campus/role permissions)
   │
   ▼
CRUD / SQLAlchemy query  ──► PostgreSQL
   │
   └── JSON response ◄──── validated response schema
```

Frontend source [`frontend/js/services/api.js`](../frontend/js/services/api.js) me API requests bhejta hai. API ka default address [`frontend/js/config/api-config.js`](../frontend/js/config/api-config.js) me `http://127.0.0.1:8010` hai.

FastAPI CORS me `http://localhost:5173` aur `http://127.0.0.1:5173` allow hain. Isse local frontend browser se API ko call kar sakta hai.

---

## 2. Backend folder ka map

| Folder/file | Iska kaam |
|---|---|
| [`app/main.py`](../backend/app/main.py) | FastAPI application banata hai, CORS configure karta hai aur active routers register karta hai. |
| [`app/api/routes/`](../backend/app/api/routes) | HTTP endpoints: request receive karna, dependency lena, service call karna aur response dena. |
| [`app/api/dependencies.py`](../backend/app/api/dependencies.py) | Bearer JWT verify karke database se current user nikalta hai. |
| [`app/schemas/`](../backend/app/schemas) | Pydantic input/output models: request fields, types aur length/range checks. |
| [`app/services/`](../backend/app/services) | Business rules: kaun report dekh/edit kar sakta hai, status kaise badlega, priority kaise calculate hogi. |
| [`app/crud/`](../backend/app/crud) | SQLAlchemy ke common database reads/writes. |
| [`app/models/`](../backend/app/models) | Python classes jo PostgreSQL tables ko represent karti hain. |
| [`app/core/`](../backend/app/core) | Settings, roles/status constants, password aur JWT helpers. |
| [`app/db/database.py`](../backend/app/db/database.py) | SQLAlchemy engine, session factory aur request ke liye database session. |
| [`alembic/`](../backend/alembic) | Database schema ke versioned migrations. |
| [`tests/`](../backend/tests) | API permissions, workflow aur service behavior ke automated tests. |
| [`scripts/`](../backend/scripts) | Database seed aur maintenance utilities. |

**Dhyan do:** `backend/app/routes/` me kuch legacy route files bhi hain. Active application `app/main.py` me `app/api/routes/...` wale routers include karta hai. API me behavior dekhte waqt pehle active route ko follow karo.

---

## 3. Ek request backend me kaise guzarti hai?

Misal ke liye student report submit karta hai:

1. Browser JSON request `/issues` ko bhejta hai. Protected request me `Authorization: Bearer <token>` header hota hai.
2. FastAPI route `IssueCreate` schema se body validate karta hai. Galat type ya missing/extra field ho to request database tak nahi jaati.
3. `get_current_user` token decode karta hai, token ke `sub` se user ID leta hai, phir `users` table me account load karta hai.
4. `issue_service.create_issue()` category check karta hai, creator ID aur campus ID authenticated user se set karta hai, priority nikalta hai.
5. CRUD/database layer `issues` row aur initial `status_history` row save karti hai.
6. Backend `IssueRead` response banakar JSON ke roop me browser ko bhejta hai.

Is separation ka fayda: route HTTP par focus rakhta hai, service rules par, aur CRUD database query par.

### Chhote technical words

| Word | Seedha matlab |
|---|---|
| Endpoint/route | Backend ka URL jahan ek specific kaam hota hai. |
| JSON | Frontend aur backend ke beech bheja gaya structured data. |
| Bearer token | Login ke baad mila signed proof; protected API request ke saath bheja jata hai. |
| Schema | Request/response data ka expected format aur validation rules. |
| ORM/SQLAlchemy | Python objects se database rows/query ko handle karne wali library. |
| Transaction/commit | Related DB changes ko ek saath save karna. |
| Migration | Database tables/columns ke versioned changes. |

---

## 4. Authentication: password se token tak

### Registration

`POST /api/auth/register` ko name, email aur password milta hai. `RegisterRequest` email aur password length validate karta hai. `auth_service.register_user()` duplicate email check karta hai aur plaintext password ke bajay bcrypt hash save karta hai. Public registration `create_user()` ka default role `student` hai. Client request me role bhejkar admin nahi ban sakta.

### Login aur JWT

`POST /api/auth/login` JSON body leta hai. `POST /api/auth/token` Swagger ke OAuth2 form ke liye form fields leta hai. Dono `login_user()` service call karte hain. Password hash verify hone par JWT issue hota hai. Token me `sub` user ID hota hai; permissions ke liye role JWT/frontend se trust nahi kiya jata.

[`app/core/security.py`](../backend/app/core/security.py) JWT expiry default 30 minute rakhta hai. Algorithm aur duration `.env`/settings se configure ho sakte hain. Refresh-token endpoint is backend me maujood nahi hai.

### Har protected request ka user

`get_current_user()` token signature/expiry verify karta hai, user ID database se read karta hai aur inactive account ko `401` deta hai. Isliye login ke baad account deactivate ho, to purana token bhi agle protected request par reject hota hai. Role hamesha current database row se aata hai.

### Is waqt code me ek zaroori login mismatch

Current [`auth_service.py`](../backend/app/services/auth_service.py) me `login_user()` password verify karne ke baad sirf `campus_admin` ya `org_admin` role allow karta hai; student role par `Only Admin can login` error deta hai. Lekin public registration student account banata hai aur frontend ka student sign-in bhi `/api/auth/login` call karta hai. Isliye current code state me normal student login fail hoga. Yeh password galat hone ka signal nahi, login service ka role rule mismatch hai. Student aur admin sign-in ko alag rakhne ke liye is condition ko admin-only flow se jodna ya shared login endpoint se hata kar dashboard/API permissions par role restriction rakhna hoga.

---

## 5. Roles aur authorization

Backend ke accepted roles [`app/core/constants.py`](../backend/app/core/constants.py) me hain:

| Role | Scope aur common kaam |
|---|---|
| `student` | Apne reports; campus linked ho to us campus ki community issues; visible issue par comments/upvotes/abuse report. |
| `campus_admin` | Apne assigned campus ke issues dekhna aur unka status/priority manage karna. User directory bhi sirf apne campus tak limited hai. |
| `org_admin` | Organization-wide issues, campus directory/manage operations, admin dashboard counts, user directory, moderation aur escalation. |

Frontend page guard sirf navigation/UI ko control karta hai. Asli security backend service aur API route me hai. Example: `/admin/dashboard` route sirf `org_admin` allow karta hai; issue management service campus admin ko sirf apne campus ki issue manage permission deta hai. Campus ID request body se trust nahi hoti.

---

## 6. PostgreSQL tables aur unke relations

Models [`app/models/`](../backend/app/models) me hain. Main tables:

| Table/model | Kya store hota hai |
|---|---|
| `users` | Name, unique email, password hash, role, optional campus ID, active flag. |
| `campuses` | Campus name, organization label, active flag. |
| `categories` | Issue category aur active flag. |
| `issues` | Title, description, category, optional campus, creator, status/priority, anonymous flag aur timestamps. |
| `status_history` | Har status change ka old/new status, kisne badla, note aur timestamp. |
| `comments` | Issue par user ka comment aur timestamps. |
| `upvotes` | User aur issue ka vote; same pair ke liye unique constraint hai. |
| `abuse_reports` | Issue ya comment ko report karne ka reason, status aur review timestamps. Ek report ek hi target ko refer karti hai. |
| `moderation` | Abuse report par approve/reject action, actor aur note. |
| `reveal_logs` | Anonymous creator identity reveal ke liye audit record ka model; current route list me iska public endpoint nahi hai. |

Relations me ek campus ke kai users/issues ho sakte hain; issue category aur creator se linked hai; issue ke comments, votes aur history alag tables me rehte hain. `status_history.issue_id`, comments aur upvotes par foreign keys hain; kuch dependent rows issue delete hone par cascade se delete hote hain.

### Private report ka database behavior

Migration `0003_private_drafts` ne `issues.campus_id` ko nullable kiya. Campus na ho to report `campus_id = NULL` ke saath save hoti hai. Query sirf creator ko us draft ko dikhaati hai. Student active campus choose kare to `/api/users/me/campus` account ko ek baar link karta hai aur uske unassigned drafts ko us campus ke saath link karta hai. Is point ke baad reports campus feed me visible ho sakti hain.

---

## 7. Issue lifecycle aur priority

### Status transitions

Status changes [`workflow_service.py`](../backend/app/services/workflow_service.py) validate karta hai. Valid transitions:

| Abhi ka status | Agla allowed status |
|---|---|
| `open` | `in_progress`, `closed` |
| `in_progress` | `open`, `resolved` |
| `resolved` | `in_progress`, `closed` |
| `closed` | Koi nahi; final state |

`open` se seedha `closed` karne ke liye note/reason required hai. Status badalne par issue update aur history row ek transaction me save hote hain. `resolved_at` aur `closed_at` bhi update hote hain.

### Priority calculation

[`priority_service.py`](../backend/app/services/priority_service.py) me automatic base level upvote count se banta hai: 3 se `medium`, 10 se `high`, 25 se `critical`. Safety/security/health/harassment/fire category ek level upar karti hai. 14 din se unresolved issue ek aur level upar jaata hai; maximum `critical` hai. Admin manually priority update ya recalculate bhi kar sakta hai, permission ke saath.

---

## 8. Active API endpoint map

`app/main.py` routers ko active app me include karta hai. Local Swagger UI aam taur par `/docs` par available hai.

| Method aur path | Kya karta hai | Access |
|---|---|---|
| `GET /` | Backend running message. | Public |
| `GET /health` | Health check. | Public |
| `POST /api/auth/register` | Student account registration. | Public |
| `POST /api/auth/login` | JSON login; current code me admin roles hi accept hote hain. | Public |
| `POST /api/auth/token` | Swagger OAuth2 form login; wahi login service use karta hai. | Public |
| `GET /api/users/me` | Current profile. | Authenticated |
| `POST /api/users/me/campus` | Student ko ek active campus select karne deta hai. | Student |
| `GET /api/users/` | User directory: campus admin ko apne campus ki, org admin ko organization ki. | Campus/org admin |
| `GET /api/campuses/`, `GET /api/campuses/{id}` | Campus list/detail. | Authenticated |
| `POST /api/campuses/`, `PUT /api/campuses/{id}` | Campus create/update. | Org admin |
| `GET /issues/categories` | Active issue categories list. | Authenticated |
| `POST /issues/categories` | Category create. | Org admin |
| `POST /issues` | Issue create; server user/campus set karta hai. | Authenticated |
| `GET /issues`, `GET /issues/mine` | Scope ke hisaab se issue list ya apni reports. | Authenticated |
| `GET /issues/{id}` | Visible issue detail. | Authenticated + campus scope |
| `PATCH /issues/{id}`, `DELETE /issues/{id}` | Apna open issue edit/delete. | Creator only |
| `PATCH /issues/{id}/status`, `/priority`; `POST /issues/{id}/recalculate-priority` | Issue manage/recalculate. | Apne campus ka campus admin ya org admin |
| `GET /issues/{id}/history` | Issue status history. | Authenticated + campus scope |
| `GET/POST /issues/{id}/comments` | Comments read/add. | Authenticated + campus scope |
| `PATCH/DELETE /issues/{id}/comments/{comment_id}` | Apna comment edit/delete. | Comment owner + campus scope |
| `GET/POST/DELETE /issues/{id}/upvote` | Vote state/count, vote add/remove. | Authenticated + campus scope |
| `POST /reports/` | Issue/comment abuse report submit. | Authenticated + campus scope |
| `GET /reports/?status=pending` | Abuse reports list. | Org admin |
| `POST /moderate` | Abuse report approve/reject. | Org admin |
| `POST /escalations` | Pending report ke issue ko critical priority tak escalate karta hai. | Org admin |
| `GET /admin/dashboard` | Total users, issues aur pending abuse reports counts. | Org admin |

`GET /issues` me `status`, `priority`, `category_id`, `campus_id`, `search`, `sort`, `page`, `page_size` filters hain. Non-org users ka campus scope server lagata hai; client query se doosre campus ka data nahi khulna chahiye.

---

## 9. Validation aur errors

Pydantic schemas input ki shape pehle check karte hain. Misal: issue title 5–150 characters, description 10–5,000 characters, valid category ID; `extra="forbid"` se client `creator_id`, `campus_id`, `role`, `status` jaise protected fields add nahi kar sakta.

| HTTP code | Aam matlab |
|---|---|
| `400` | Rule ya status transition invalid. |
| `401` | Token missing/invalid/expired, inactive account, ya current login policy ke hisaab se role not accepted. |
| `403` | User authenticated hai, par is action ka role permission nahi. |
| `404` | Record nahi mila ya current user's campus scope se bahar hai. Scope se bahar par 404 dena issue existence leak kam karta hai. |
| `409` | Duplicate upvote, already-reviewed report, ya state conflict. |
| `422` | Request body/query schema validation fail. |

---

## 10. Database migrations aur configuration

SQLAlchemy engine `DATABASE_URL` se PostgreSQL se connect karta hai. Har API request ko `get_db()` ek session deta hai aur response ke baad close karta hai. Settings [`app/core/config.py`](../backend/app/core/config.py) backend ke `.env` se load hoti hain.

`.env` me required settings ke naam:

```text
DATABASE_URL=<PostgreSQL connection string>
SECRET_KEY=<long random secret>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Real secret/password ko source code ya shared document me mat rakho. `.env` private local config hai.

Alembic migration history:

1. `36d643154208_create_users_and_campuses_tables.py` users/campuses banata hai.
2. `0002_issues_categories_history.py` categories, issues, history aur interaction/report tables banata hai.
3. `0003_private_issue_drafts.py` issue ka campus nullable karta hai aur starter categories seed karta hai.

`backend/schema.sql` khud Alembic ko source of truth batata hai; schema export ko latest migration ka replacement mat samjho.

---

## 11. Project local machine par kaise chalao

PowerShell me backend start karne ke liye:

```powershell
cd C:\Users\Vikky\Campus-Pulse\backend
.\venv\Scripts\Activate.ps1
python -m alembic upgrade head
python -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

Alag terminal me frontend:

```powershell
cd C:\Users\Vikky\Campus-Pulse\frontend
python -m http.server 5173
```

Browser me:

- Frontend: `http://localhost:5173/`
- API health: `http://127.0.0.1:8010/health`
- Swagger docs: `http://127.0.0.1:8010/docs`

Health endpoint sirf batata hai server response de raha hai; current `/health` handler database query nahi chalata. Isliye health response se database connection ya har feature ka end-to-end behavior prove nahi hota. Database migrate hona chahiye aur ek authenticated API request/DB query separately check karni hoti hai.

Tests backend folder se:

```powershell
cd C:\Users\Vikky\Campus-Pulse\backend
.\venv\Scripts\Activate.ps1
python -m pytest -q
```

Test fixture aam taur par in-memory SQLite aur dependency overrides use karta hai. Isliye tests business rules ko verify karte hain, par akela test run live PostgreSQL `.env` configuration ka proof nahi hota.

---

## 12. Is backend me abhi kya nahi hai ya dhyan dena hai

1. **Student login mismatch:** `login_user()` current code me students reject karta hai, lekin registration aur student UI student role use karte hain. Isko resolve kiye bina student sign-in nahi chalega.
2. **No refresh token:** Access token expire hone par user ko dobara login karna padta hai.
3. **User directory read-only hai:** `GET /api/users/` list deta hai; role edit ya arbitrary account management endpoint nahi hai.
4. **Analytics API limited hai:** `/admin/dashboard` basic totals deta hai. Frontend ke weekly/category charts issues list se calculate hote hain; schemas me analytics classes hone ka matlab alag analytics endpoint available hona nahi hai.
5. **Campus assignment one-time hai:** Student sirf unassigned account par active campus select karta hai. API existing campus link ko replace nahi karti.
6. **Campus Admin aur Org Admin ke dashboard API alag hain:** `/admin/dashboard` endpoint Org Admin only hai; campus admin ka issue view campus-scoped issue APIs se aata hai.

Yeh list code behavior ko samajhne ke liye hai; yeh saari limitations fix karne ka claim nahi karti.

---

## 13. File path se code follow karne ka learning order

Backend ko khud padhne ke liye yeh order rakho:

1. [`app/main.py`](../backend/app/main.py): kaunse routers active hain?
2. [`api/routes/auth.py`](../backend/app/api/routes/auth.py): login request kahan enter hoti hai?
3. [`services/auth_service.py`](../backend/app/services/auth_service.py): password aur role rule kahan hai?
4. [`api/dependencies.py`](../backend/app/api/dependencies.py): token se current database user kaise milta hai?
5. [`models/`](../backend/app/models): table fields/foreign keys kya hain?
6. [`schemas/issue.py`](../backend/app/schemas/issue.py): issue request me kaunse fields allowed hain?
7. [`api/routes/issues.py`](../backend/app/api/routes/issues.py): issue HTTP paths.
8. [`services/issue_service.py`](../backend/app/services/issue_service.py): issue access, campus filtering, create/update rules.
9. [`services/workflow_service.py`](../backend/app/services/workflow_service.py): status transition aur history.
10. [`tests/`](../backend/tests): rules ke expected examples.

**Ek line me:** Routes request lete hain, schemas input check karte hain, dependencies user/DB session deti hain, services decisions leti hain, CRUD/SQLAlchemy data store karta hai, aur response schema output ko shape deta hai.
