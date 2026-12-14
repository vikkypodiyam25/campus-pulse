from datetime import timedelta
from types import SimpleNamespace

from app.api.dependencies import get_current_user
from app.core.constants import Role
from app.models.campus import Campus
from app.models.category import Category
from app.models.issue import Issue
from app.models.user import User
from app.utils.time_utils import utcnow


def actor(client, user_id=1, role=Role.STUDENT, campus_id=1):
    user = SimpleNamespace(id=user_id, role=role, campus_id=campus_id, is_active=True)
    client.app.dependency_overrides[get_current_user] = lambda: user
    return user


def seed(db):
    campus1 = Campus(name="North Campus", organization="Example University")
    campus2 = Campus(name="South Campus", organization="Example University")
    category = Category(name="Facilities", description="Facilities")
    db.add_all([campus1, campus2, category])
    db.flush()
    for user_id, role, campus_id in [(1, Role.STUDENT, campus1.id), (2, Role.STUDENT, campus1.id),
                                     (3, Role.STUDENT, campus1.id), (4, Role.STUDENT, campus1.id),
                                     (5, Role.CAMPUS_ADMIN, campus1.id), (6, Role.CAMPUS_ADMIN, campus2.id),
                                     (9, Role.ORG_ADMIN, None)]:
        db.add(User(id=user_id, name=f"User {user_id}", email=f"user{user_id}@example.org",
                    password_hash="not-used", role=role, campus_id=campus_id))
    db.commit()
    return campus1, campus2, category


def create_issue(client, category_id, **values):
    payload = {"title": "Broken water fountain", "description": "Water is leaking in the main hall.",
               "category_id": category_id}
    payload.update(values)
    return client.post("/issues", json=payload)


def test_rules_create_scope_and_daily_limit(client, db):
    campus1, campus2, category = seed(db)
    actor(client, campus_id=campus1.id)
    created = create_issue(client, category.id)
    assert created.status_code == 201
    issue_id = created.json()["id"]
    assert create_issue(client, category.id, title="Campus-wide request", campus_id=None).status_code == 403
    assert create_issue(client, category.id, title="Other campus request", campus_id=campus2.id).status_code == 403
    actor(client, user_id=6, role=Role.CAMPUS_ADMIN, campus_id=campus2.id)
    assert client.get(f"/issues/{issue_id}").status_code == 404
    actor(client, user_id=9, role=Role.ORG_ADMIN, campus_id=None)
    assert client.get(f"/issues/{issue_id}").status_code == 200
    global_issue = create_issue(client, category.id, title="Organization-wide issue", campus_id=None)
    assert global_issue.status_code == 201 and global_issue.json()["campus_id"] is None
    actor(client, user_id=2, campus_id=campus1.id)
    assert client.get(f"/issues/{global_issue.json()['id']}").status_code == 200
    for index in range(5):
        assert create_issue(client, category.id, title=f"Member report number {index}").status_code == 201
    assert create_issue(client, category.id, title="Sixth report today").status_code == 429


def test_rules_upvotes_are_unique_self_blocked_and_removable(client, db):
    campus, _, category = seed(db)
    actor(client, campus_id=campus.id)
    issue_id = create_issue(client, category.id).json()["id"]
    assert client.post(f"/issues/{issue_id}/upvote").status_code == 409
    actor(client, user_id=2, campus_id=campus.id)
    assert client.post(f"/issues/{issue_id}/upvote").status_code == 200
    assert client.post(f"/issues/{issue_id}/upvote").status_code == 409
    assert client.delete(f"/issues/{issue_id}/upvote").status_code == 200
    assert client.delete(f"/issues/{issue_id}/upvote").status_code == 404


def test_rules_reopen_window_and_resolution_note(client, db):
    campus, _, category = seed(db)
    actor(client, campus_id=campus.id)
    issue_id = create_issue(client, category.id, is_anonymous=True).json()["id"]
    anonymous_comment = client.post(f"/issues/{issue_id}/comments", json={"body": "Reporter follow-up"})
    assert anonymous_comment.status_code == 201 and anonymous_comment.json()["user_id"] is None
    actor(client, user_id=5, role=Role.CAMPUS_ADMIN, campus_id=campus.id)
    assert client.patch(f"/issues/{issue_id}/status", json={"new_status": "acknowledged"}).status_code == 200
    assert client.patch(f"/issues/{issue_id}/status", json={"new_status": "in_progress"}).status_code == 200
    assert client.patch(f"/issues/{issue_id}/status", json={"new_status": "resolved", "note": "short"}).status_code == 422
    assert client.patch(f"/issues/{issue_id}/status", json={"new_status": "resolved", "note": "The repair is complete"}).status_code == 200
    issue = db.get(Issue, issue_id)
    assert issue.first_response_at is not None
    assert client.get(f"/issues/{issue_id}").json()["creator_id"] is None
    actor(client, user_id=1, campus_id=campus.id)
    assert client.get(f"/issues/{issue_id}").json()["can_reopen"] is True
    assert client.patch(f"/issues/{issue_id}/status", json={"new_status": "open"}).status_code == 200
    actor(client, user_id=5, role=Role.CAMPUS_ADMIN, campus_id=campus.id)
    client.patch(f"/issues/{issue_id}/status", json={"new_status": "acknowledged"})
    client.patch(f"/issues/{issue_id}/status", json={"new_status": "in_progress"})
    client.patch(f"/issues/{issue_id}/status", json={"new_status": "resolved", "note": "The repair is complete"})
    issue = db.get(Issue, issue_id)
    issue.resolved_at = utcnow() - timedelta(days=8)
    db.commit()
    actor(client, user_id=1, campus_id=campus.id)
    assert client.get(f"/issues/{issue_id}").json()["can_reopen"] is False
    assert client.patch(f"/issues/{issue_id}/status", json={"new_status": "open"}).status_code == 409


def test_rules_comments_internal_scope_and_closed_conflict(client, db):
    campus, _, category = seed(db)
    actor(client, campus_id=campus.id)
    issue_id = create_issue(client, category.id).json()["id"]
    assert client.post(f"/issues/{issue_id}/comments", json={"body": "Private staff note", "is_internal": True}).status_code == 403
    actor(client, user_id=5, role=Role.CAMPUS_ADMIN, campus_id=campus.id)
    assert client.post(f"/issues/{issue_id}/comments", json={"body": "Internal review only", "is_internal": True}).status_code == 201
    staff_public = client.post(f"/issues/{issue_id}/comments", json={"body": "We are checking this now"})
    assert staff_public.status_code == 201
    assert client.get(f"/issues/{issue_id}").json()["first_response_at"] is not None
    actor(client, user_id=1, campus_id=campus.id)
    comments = client.get(f"/issues/{issue_id}/comments").json()
    assert len(comments) == 1 and comments[0]["is_internal"] is False
    actor(client, user_id=5, role=Role.CAMPUS_ADMIN, campus_id=campus.id)
    client.patch(f"/issues/{issue_id}/status", json={"new_status": "acknowledged"})
    client.patch(f"/issues/{issue_id}/status", json={"new_status": "in_progress"})
    client.patch(f"/issues/{issue_id}/status", json={"new_status": "resolved", "note": "The repair is complete"})
    client.patch(f"/issues/{issue_id}/status", json={"new_status": "closed"})
    assert client.post(f"/issues/{issue_id}/comments", json={"body": "This should be rejected"}).status_code == 409
from app.models.abuse_report import AbuseReport
from app.models.reveal_log import RevealLog
from app.models.upvote import Upvote


def test_rules_merge_transfers_upvotes_once_and_records_target(client, db):
    campus, _, category = seed(db)
    actor(client, user_id=9, role=Role.ORG_ADMIN, campus_id=None)
    target = create_issue(client, category.id, title="Main broken water fountain", campus_id=campus.id).json()
    duplicate = create_issue(client, category.id, title="Another broken drinking station", campus_id=campus.id).json()
    actor(client, user_id=2, campus_id=campus.id)
    assert client.post(f"/issues/{target['id']}/upvote").status_code == 200
    assert client.post(f"/issues/{duplicate['id']}/upvote").status_code == 200
    actor(client, user_id=5, role=Role.CAMPUS_ADMIN, campus_id=campus.id)
    merged = client.post(f"/issues/{duplicate['id']}/merge/{target['id']}")
    assert merged.status_code == 200
    assert merged.json()["status"] == "merged"
    assert merged.json()["merged_into_id"] == target["id"]
    assert db.query(Upvote).filter(Upvote.issue_id == target["id"]).count() == 1
    assert db.query(Upvote).filter(Upvote.issue_id == duplicate["id"]).count() == 0
    assert client.get(f"/issues/{duplicate['id']}/history").json()[-1]["new_status"] == "merged"


def test_rules_abuse_threshold_moderation_and_anonymous_reveal(client, db):
    campus, _, category = seed(db)
    actor(client, campus_id=campus.id)
    issue = create_issue(client, category.id, is_anonymous=True).json()
    issue_id = issue["id"]
    assert client.post(f"/issues/{issue_id}/reveal-reporter", json={"reason": "Investigate serious abuse"}).status_code == 403
    first_report = client.post("/reports/", json={"issue_id": issue_id, "reason": "Abuse", "description": "Review this report"})
    assert first_report.status_code == 201 and first_report.json()["reporter_id"] is None
    for member_id in (2, 3):
        actor(client, user_id=member_id, campus_id=campus.id)
        response = client.post("/reports/", json={"issue_id": issue_id, "reason": "Spam"})
        assert response.status_code == 201
    assert client.post("/reports/", json={"issue_id": issue_id, "reason": "Spam"}).status_code == 409
    assert client.get(f"/issues/{issue_id}").status_code == 404
    actor(client, user_id=9, role=Role.ORG_ADMIN, campus_id=None)
    report = db.query(AbuseReport).filter(AbuseReport.issue_id == issue_id).first()
    revealed = client.post(f"/issues/{issue_id}/reveal-reporter", json={"reason": "Investigate credible abuse"})
    assert revealed.status_code == 200 and revealed.json()["reporter_id"] == 1
    assert db.query(RevealLog).filter(RevealLog.issue_id == issue_id).count() == 1
    assert client.post("/moderate", json={"report_id": report.id, "action": "reject", "reason": "Remove abuse"}).status_code == 200
    actor(client, user_id=1, campus_id=campus.id)
    assert client.get(f"/issues/{issue_id}").status_code == 404
from datetime import date, datetime, time, timezone

from app.services.priority_service import FIRST_RESPONSE_TARGET, overdue_state


def test_rules_overdue_uses_strict_target_boundaries(client, db):
    campus, _, category = seed(db)
    actor(client, campus_id=campus.id)
    issue_data = create_issue(client, category.id).json()
    issue = db.get(Issue, issue_data["id"])
    raised = issue.created_at.replace(tzinfo=timezone.utc) if issue.created_at.tzinfo is None else issue.created_at
    at_target = overdue_state(db, issue, now=raised + FIRST_RESPONSE_TARGET)
    just_after = overdue_state(db, issue, now=raised + FIRST_RESPONSE_TARGET + timedelta(microseconds=1))
    assert at_target["first_response_overdue"] is False
    assert just_after["first_response_overdue"] is True
    issue.status = "resolved"
    db.commit()
    resolved_state = overdue_state(db, issue, now=raised + FIRST_RESPONSE_TARGET + timedelta(days=2))
    assert resolved_state["is_escalated"] is False


def test_weekly_report_scope_and_metrics(client, db):
    campus, _, category = seed(db)
    monday = date(2026, 12, 7)
    start = datetime.combine(monday, time.min, tzinfo=timezone.utc)
    actor(client, user_id=9, role=Role.ORG_ADMIN, campus_id=None)
    issue = Issue(title="Weekly report issue", description="A valid report description", category_id=category.id,
                  campus_id=campus.id, creator_id=1, created_at=start + timedelta(hours=1),
                  updated_at=start + timedelta(hours=1), status="open", priority="low")
    db.add(issue)
    db.commit()
    actor(client, user_id=5, role=Role.CAMPUS_ADMIN, campus_id=campus.id)
    response = client.get("/admin/analytics/weekly", params={"campus_id": campus.id, "week_start": monday.isoformat()})
    assert response.status_code == 200
    assert response.json()["issues_raised"] == 1
    assert response.json()["median_hours_to_first_response"] is None
    assert response.json()["median_hours_to_resolve"] is None
    assert response.json()["top_categories"] == [{"category": "Facilities", "issues_raised": 1}]
    other_campus = client.get("/admin/analytics/weekly", params={"campus_id": campus.id + 1, "week_start": monday.isoformat()})
    assert other_campus.status_code == 404
    assert client.get("/admin/analytics/weekly", params={"campus_id": campus.id, "week_start": "2026-12-08"}).status_code == 422
