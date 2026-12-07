# Campus Pulse Backend — Equal 4 Member Work Plan

## Scope and current status

Yeh plan **sirf backend** ke kaam ke liye hai. Frontend is document ke scope mein nahi hai. Repository mein kai backend files filhaal khaali placeholders hain; neeche har member ke saamne file ka naam aur usmein implement hone wala kaam diya hai.

Kaam ko sirf file count se equal nahi maana gaya. Har member ko ek complete feature area, uske tests, migration/data work aur handoff diya gaya hai. Target yeh hai ki chaaron ko lagbhag ek sprint ka barabar effort mile.

## Equal ownership overview

| Member | Feature area | Apne kaam ka end result |
| --- | --- | --- |
| 1 | App foundation, authentication, users, campuses | App/database setup, login/register aur campus/user APIs |
| 2 | Issue lifecycle, status, priority | Issue create/read/update, valid workflow aur status history |
| 3 | Upvotes, comments, user reports/analytics | Community actions aur report data APIs |
| 4 | Moderation, escalation, admin actions | Admin review, escalation aur moderation workflow |

Har member apne feature ke tests likhega aur apni branch par related changes verify karega. Full-suite integration sab milkar karein; Member 4 par akela release/testing ka load nahi hai.

### Equal workload kaise maintain karna hai

- Har member ko apne feature ke **implementation + tests + migration/DB work + handoff** diye gaye hain; kisi ek member ko sirf tests ya sirf documentation nahi di gayi.
- File count ko workload na samjhein: `main.py`/database setup jaisi foundational files ka effort ek khaali package marker se kaafi zyada hai.
- Sprint plan banate waqt tasks ko same estimate scale (jaise 1/2/3 points) dein. Chaaron members ka total estimate barabar rakhein; agar kisi ka total zyada ho to uske tests, migration ya chhote endpoint task ko kam-loaded member ko transfer karein.
- Har feature owner apne tests aur apna integration check khud kare. Full-suite run/review ko chaaron mein phase ke hisaab se rotate karein; yeh Member 4 ka permanent extra task nahi.
- Week ke beech koi feature unexpectedly bada nikle to next listed task us member ko dene se pehle workload dobara balance karein.

---

## Member 1 — Backend foundation, authentication aur campus/user data

**Goal:** Backend ko chalne layak base dena aur identity/campus APIs complete karna. Is area ke setup tasks Member 1 ko diye gaye hain, isliye doosre members ko auth/database wiring alag se nahi karni padegi.

| File | Is file mein kya work hoga |
| --- | --- |
| `backend/app/main.py` | FastAPI app, CORS, root/health endpoints aur final routers register karna. Member 1 file owner hai; doosre members apne routers ready karke registration ke liye handoff denge. |
| `backend/app/core/config.py` | Environment se database URL, secret key, token algorithm/expiry aur app settings validate karke load karna. |
| `backend/app/core/security.py` | Password hash/verify aur access-token create/decode helpers. Secrets/password hashes response mein kabhi na bhejein. |
| `backend/app/core/constants.py` | Canonical roles, issue statuses aur priorities define karna; Members 2–4 ke saath values pehle agree karna. |
| `backend/app/api/dependencies.py` | Request DB session aur authenticated current-user dependencies provide karna. |
| `backend/app/db/database.py` | SQLAlchemy engine, session factory, base class aur request ke baad session cleanup. |
| `backend/app/core/permissions.py` | Shared signed-in, role aur campus-scope permission helpers; admin-specific rules Member 4 ke inputs se jodna. |
| `backend/app/models/user.py` | User identity, password hash, role, campus relationship aur active state ka database model. |
| `backend/app/models/campus.py` | Campus identity/name/organization aur active state ka model. |
| `backend/app/schemas/auth.py` | Register/login request aur token response validation. |
| `backend/app/schemas/user.py` | User create/read/update schemas; private password fields ko output se exclude karna. |
| `backend/app/schemas/campus.py` | Campus create/read/update payload validation. |
| `backend/app/crud/user.py` | User create, lookup aur update database queries. |
| `backend/app/crud/campus.py` | Campus list/detail/create/update database queries. |
| `backend/app/services/auth_service.py` | Registration/login use cases: validation, password verification, user lookup aur token issue. |
| `backend/app/api/routes/auth.py` | Register/login HTTP endpoints; schemas/dependencies/service ka istemal. |
| `backend/app/api/routes/users.py` | Current user profile aur allowed user read/update endpoints. |
| `backend/app/api/routes/campuses.py` | Campus listing/detail aur authorized campus management endpoints. |
| `backend/app/utils/validators.py` | Reusable backend input checks jo multiple routes/services mein kaam aate hain. |
| `backend/tests/conftest.py` | Isolated test database, API test client, dependency overrides aur common fixtures. |
| `backend/tests/test_auth.py` | Registration/login success/failure, password handling aur token checks. |
| `backend/tests/test_users.py` | Profile read/update, validation aur access control. |
| `backend/tests/test_campuses.py` | Campus list/detail aur allowed/blocked management access. |
| `backend/requirements.txt` | Backend aur test dependencies ko declare/maintain karna. |
| `backend/.env.example` | Required env variable names aur fake sample values; real credentials nahi. |
| `backend/alembic.ini` | Alembic migration configuration ko app/database settings ke saath wire karna. |
| `backend/app/__init__.py`, `backend/app/core/__init__.py`, `backend/app/api/__init__.py`, `backend/app/db/__init__.py` | Python package boundaries stable rakhna; unnecessary import side effects avoid karna. |
| `backend/app/models/__init__.py` | Sab model classes register/import karna taaki SQLAlchemy metadata aur Alembic unhein discover kar sake; model owners se imports lena. |
| `backend/app/schemas/__init__.py`, `backend/app/crud/__init__.py` | Package markers; shared exports sirf jab zaroori hon. |
| `backend/app/utils/__init__.py`, `backend/tests/__init__.py` | Package markers; imports ko lightweight rakhna. |
| `backend/app/api/routes/__init__.py` | Router aggregator; Members 2–4 ke route routers ko `main.py` tak expose karna. |
| `backend/scripts/seed.py` | Local/demo ke liye repeatable campuses/categories/users seed karna; production secrets/passwords hard-code nahi. |
| `backend/scripts/create_admin.py` | Initial admin create karne ka safe command; password prompt/env se le, source mein hard-code na ho. |
| `README.md` | Root setup section ko backend run/test instructions ke saath accurate rakhna. |

**Member 1 ka handoff:** DB dependency, token format, user/campus fields, role names aur campus authorization contract sabko share karna.

---

## Member 2 — Issue data aur lifecycle

**Goal:** Issue submit hone se lekar status/priority update aur history tak ka backend flow complete karna.

| File | Is file mein kya work hoga |
| --- | --- |
| `backend/app/models/category.py` | Selectable issue categories aur unki active state persist karna. |
| `backend/app/models/issue.py` | Title/description, category, campus, creator, status, priority, timestamps aur anonymous flag (agar feature enabled ho) store karna. |
| `backend/app/models/status_history.py` | Har status transition ka old/new value, actor, time aur optional note record karna. |
| `backend/app/schemas/issue.py` | Issue create/read/update/list schemas; client ko protected owner/status fields freely set na karne dena. |
| `backend/app/crud/issue.py` | Issue create, detail/list/filter/pagination aur update queries; campus/user scope DB query mein lagana. |
| `backend/app/services/issue_service.py` | Issue create/list/detail/update use cases, category/campus validation aur access checks. |
| `backend/app/services/workflow_service.py` | Allowed status transitions enforce karna aur history write ko status update ke saath atomic rakhna. |
| `backend/app/services/priority_service.py` | Team ke agreed rules se priority calculate/update karna; deterministic aur testable rules rakhna. |
| `backend/app/utils/time_utils.py` | UTC/timezone-aware timestamps aur common time conversion. |
| `backend/app/utils/response.py` | Common response formatting, agar team response envelope choose kare; HTTP error codes ko preserve karna. |
| `backend/app/api/routes/issues.py` | Issue create/list/detail/my-issues aur permitted update/status HTTP endpoints; logic services mein rahe. |
| `backend/schema.sql` | Chosen schema reference/export maintain karna. Alembic ke saath source of truth pehle decide karna. |
| `backend/alembic/versions/` | Category/issue/history table migrations aur constraints. Model change ke saath migration add karna. |
| `backend/tests/test_issues.py` | Issue create/read/filter/pagination, invalid payload aur campus permission tests. |
| `backend/tests/test_workflow.py` | Valid/invalid transitions aur status history tests. |
| `backend/tests/test_priority.py` | Priority rules ke expected outputs. |
| `backend/scripts/close_resolved.py` | Agreed rule ke mutabiq resolved issues close karne ka controlled command; dry-run support rakhna. |

**Member 2 ka handoff:** Issue fields/response contract, status transition table, priority rules aur migration notes Members 3–4 ko dena.

---

## Member 3 — Upvotes, comments aur reports

**Goal:** Issue par student interactions aur report/analytics data ke APIs banana. Moderation decision Member 4 ka hoga; report submission/data ka owner Member 3 hai.

| File | Is file mein kya work hoga |
| --- | --- |
| `backend/app/models/upvote.py` | User-issue vote relationship aur unique constraint taaki ek user same issue ko do baar vote na kare. |
| `backend/app/models/comment.py` | Issue comment, author, body aur timestamps store karna. |
| `backend/app/models/abuse_report.py` | Report submitter, reported issue/comment, reason, review state aur timestamps. Member 4 moderation service is model ko consume karegi. |
| `backend/app/schemas/comment.py` | Comment request/response validation, text length aur safe output fields. |
| `backend/app/schemas/report.py` | Abuse report submission aur analytics report filter/response schemas; moderation action schema alag file mein rahe. |
| `backend/app/crud/upvote.py` | Vote add/remove/check/count queries; duplicate constraint errors handle karna. |
| `backend/app/crud/comment.py` | Comment create/list/pagination queries. |
| `backend/app/api/routes/upvotes.py` | Authenticated vote/unvote/state/count endpoints; duplicate vote rule enforce karna. |
| `backend/app/api/routes/comments.py` | Comment create/list endpoints with issue scope and input validation. |
| `backend/app/api/routes/reports.py` | Abuse report submit/list aur analytics report HTTP endpoints; moderation decision `moderation.py` route par rahe. |
| `backend/app/services/report_service.py` | Abuse report persistence/use cases aur campus/org aggregate reports; output ko role/campus scope se filter karna. |
| `backend/tests/test_upvotes.py` | Duplicate vote, unvote, count/state, unauthenticated aur invalid issue cases. |
| `backend/tests/test_comments.py` | Create/list, invalid body, issue scoping aur permission checks. |
| `backend/tests/test_reports.py` | Abuse report submission aur analytics totals/filter/scope correctness. |
| `backend/app/api/routes/__init__.py` integration handoff | Apne routers Member 1 ko register karne ke liye ready batana; router aggregator ka owner Member 1 hai. |

**Member 3 ka handoff:** Vote/comment response fields aur abuse report states Member 2/4 ke saath agree karna. Moderation decision ya admin-only action apne routes mein duplicate nahi karna.

---

## Member 4 — Moderation, escalation aur admin actions

**Goal:** Reports par authorized decisions aur issue escalation/admin workflows complete karna. Is member ke scope mein integration coordination hai, lekin baaki members ke feature tests/release ka akela load nahi.

| File | Is file mein kya work hoga |
| --- | --- |
| `backend/app/models/moderation.py` | Moderator decision, target, actor, action aur audit metadata persist karna. |
| `backend/app/models/reveal_log.py` | Agar anonymous identity reveal supported ho, to kis admin ne kab/kyun reveal kiya uska audit log; warna scope decision document karna. |
| `backend/app/schemas/moderation.py` | Moderation action input/output validation. |
| `backend/app/services/escalation_service.py` | Escalation trigger/state, authorized transitions aur admin follow-up rules. |
| `backend/app/services/moderation_service.py` | Member 3 ke abuse reports review karna, moderation outcome apply karna aur audit record banana. |
| `backend/app/api/routes/escalations.py` | Campus/org admin ke escalation list/detail/action endpoints with scope checks. |
| `backend/app/api/routes/moderation.py` | Moderation queue aur decision endpoints; reporter/private data unauthorized users se hide karna. |
| `backend/app/api/routes/admin.py` | Cross-campus/admin-only actions; route sirf HTTP layer ho, rules services mein hon. |
| `backend/tests/test_escalation.py` | Trigger/transition, authorization aur campus/org visibility checks. |
| `backend/tests/test_moderation.py` | Report review permission, decision result aur audit log checks. |
| `backend/tests/test_anonymous.py` | Anonymous issue identity hide/reveal access aur reveal audit checks, agar anonymous feature enabled ho. |
| `backend/app/core/permissions.py` handoff | Admin role/campus helper requirements Member 1 ko dena; shared helper file ka owner Member 1 hai. |
| `backend/app/api/routes/__init__.py` handoff | Apne routers registration ke liye Member 1 ko dena; shared aggregator edit karne se pehle coordinate karna. |
| `docs/TEAM_TASKS.md` | Team ownership/API decisions update karne mein sab members contribute karein; Member 4 akela documentation owner nahi. |

**Member 4 ka handoff:** Moderation/escalation state diagrams, role matrix aur audit fields API contract mein likhna; Member 3 ke report states se match karna.

---

## Shared work — barabar contribution ke rules

- **Har member apne feature ke tests ka owner hai.** Member 1: auth/users/campuses; Member 2: issues/workflow/priority; Member 3: comments/upvotes/reports; Member 4: moderation/escalation/anonymous.
- **Migrations model owner banayega.** Member 1 Alembic wiring maintain karega; Members 2–4 apne table changes ki migration likhenge aur Member 1 se integration review lenge.
- **Integration ka load rotate hoga.** Har phase mein jis feature ka merge ho raha hai, uska owner apne changes ka integration check karega. Doosre teen reviewers/bug reporters honge; Member 4 permanent release manager nahi.
- **API contract pehle agree hoga:** method/path, auth, body, response, errors aur role/campus scope likhe bina service/API assumptions par parallel coding na karein.
- **CRUD/model/schema/service/route responsibilities alag rakhein:** model = persisted data; schema = validation; CRUD = DB query; service = business rules; route = HTTP handling.
- **Secrets local rahen:** `backend/.env` commit na karein; `.env.example` mein sirf fake values rakhein.

## Suggested phases

| Phase | Work | Lead(s) | Sab members ka contribution |
| --- | --- | --- | --- |
| 1. Contracts/setup | Roles/statuses, DB, API shapes | 1 + 2 | 3/4 apne endpoint needs aur permission rules define karein |
| 2. Core backend | Auth, campuses, issue CRUD | 1 + 2 | 3/4 review contracts aur test fixtures use karein |
| 3. Issue actions | Workflow, votes, comments, reports | 2 + 3 | 1 auth/scope helpers support kare; 4 review moderation handoff |
| 4. Admin flow | Escalation/moderation/admin | 4 | 1 permission wiring, 2 issue transitions, 3 report states integrate karein |
| 5. Full verification | Entire test suite and seeded demo | All four | Har owner apna failing feature fix kare; merge checks rotate karein |

## Barabar completion checklist

Har member apne area ke liye:

1. Assigned files implement kare aur related database migration de (agar schema badla).
2. Happy path ke saath invalid input, no-auth aur wrong-role/scope tests add kare.
3. Apne tests run karke command/result handoff mein likhe.
4. API/schema change ho to doosre owners ko contract update de.
5. Secrets/logs mein password, token ya anonymous reporter identity expose na ho.

## Backend end-to-end demo

1. Campus/category seed ya create ho.
2. Student register/login kare.
3. Issue create ho aur list/detail se wapas mile.
4. Doosra student upvote/comment/report kar sake; duplicate vote block ho.
5. Campus admin issue status update kare aur history record ho.
6. Org admin escalation/moderation/report data dekhe, sirf authorized scope mein.
