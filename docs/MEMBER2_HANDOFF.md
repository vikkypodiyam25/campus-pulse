# Member 2 Handoff — Issue data & lifecycle

## Member 1 se kya chahiye (contract)
| Cheez | Expected |
| --- | --- |
| `app.core.constants` | `Role.STUDENT/CAMPUS_ADMIN/ORG_ADMIN`, `IssueStatus.OPEN/IN_PROGRESS/RESOLVED/CLOSED`, `Priority.LOW/MEDIUM/HIGH/CRITICAL` — **plain string constants**, har class mein `.ALL` tuple |
| `app.db.database` | `Base`, `SessionLocal` |
| `app.api.dependencies` | `get_db`, `get_current_user` (user object: `id`, `role`, `campus_id`) |
| Tables | `users.id`, `campuses.id` (`__tablename__ = "users"`, `"campuses"`) |
| `models/__init__.py` | `category`, `issue`, `status_history` import karna (Alembic discovery) |
| `routes/__init__.py` / `main.py` | `from app.api.routes.issues import router` register karna |
| Alembic | `0002_issues_categories_history.py` ka `down_revision` M1 ki migration id par set karna |

## Endpoints
| Method + Path | Auth/Role | Kaam |
| --- | --- | --- |
| `GET /issues/categories` | login | Active categories (`include_inactive` sirf org admin) |
| `POST /issues/categories` | org_admin | Category create (409 duplicate) |
| `POST /issues` | login | Issue create (201) |
| `GET /issues` | login | List: `status, priority, category_id, campus_id*, search, sort(newest/oldest/priority), page, page_size(<=100)` (*sirf org admin) |
| `GET /issues/mine` | login | Apne issues |
| `GET /issues/{id}` | login, campus scope | Detail (scope ke bahar = 404) |
| `PATCH /issues/{id}` | creator, status=open | title/description edit |
| `PATCH /issues/{id}/status` | campus_admin(own campus) / org_admin | `{new_status, note?}` |
| `PATCH /issues/{id}/priority` | campus_admin / org_admin | manual priority |
| `POST /issues/{id}/recalculate-priority` | campus_admin / org_admin | rules se recalc (open/in_progress only) |
| `GET /issues/{id}/history` | login, campus scope | Status history |

Create body: `{title(5-150), description(10-5000), category_id, is_anonymous=false}`. Extra/protected field (`status`, `campus_id`, `creator_id`, `priority`) bhejne par **422**.

## IssueRead response
`id, title, description, category_id, category_name, campus_id, creator_id*, status, priority, is_anonymous, created_at, updated_at, resolved_at, closed_at`
\* Anonymous issue par `creator_id = null` (owner ko chhodkar, admin ko bhi). Admin reveal Member 4 ke `reveal_log` flow se hoga. History ki creation entry ka `changed_by_id` bhi isi rule se hide hota hai.

## Status transition table
| From | Allowed To |
| --- | --- |
| open | in_progress, closed (note required) |
| in_progress | resolved, open |
| resolved | closed, in_progress (reopen) |
| closed | — (final) |

Invalid transition = **400**. Status update + history row ek hi transaction mein. `changed_by_id = NULL` => system job (close_resolved).

## Priority rules
1. Upvotes: >=25 critical, >=10 high, >=3 medium, else low
2. Urgent category (safety/security/health/harassment/fire in name) => +1 level
3. 14+ din purana => +1 level. Max = critical.
Upvote count Member 3 ke `app.models.upvote.Upvote(issue_id)` se aata hai (model na ho to 0).
Member 3: upvote add/remove ke baad chaaho to `issue_service.recalculate_priority` call kar sakte ho (admin-gated route hai; auto-recalc chahiye to service function ko internal helper bana lena).

## Migration notes
- Tables: `categories`, `issues`, `status_history`. Check constraints status/priority par.
- `schema.sql` sirf reference hai; source of truth **Alembic**.
- Seed ke liye M1 ki `scripts/seed.py` mein `Category` rows add karne hain (Hostel, Mess, Academics, Safety, Infrastructure, ...).

## Tests chalane ka command
`cd backend && pytest tests/test_issues.py tests/test_workflow.py tests/test_priority.py -q`
Result (M1 stubs ke saath): **53 passed**. `tests/helpers_issue.py` self-contained fixtures deta hai (SQLite in-memory); M1 ka `conftest.py` ready hone par chaaho to usi par shift kar sakte ho.

## Script
`python -m scripts.close_resolved --dry-run` / `--days 7`
