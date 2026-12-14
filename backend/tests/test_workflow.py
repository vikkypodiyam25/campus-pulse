from datetime import timedelta

import pytest
from fastapi import HTTPException

from app.core.constants import IssueStatus as S, Role
from app.crud import issue as crud
from app.models.issue import Issue
from app.models.status_history import StatusHistory
from app.services.workflow_service import (
    ALLOWED_TRANSITIONS, apply_status_change, can_transition,
)
from app.utils.time_utils import utcnow
from scripts.close_resolved import close_resolved_issues
from tests.helpers_issue import acting, category, client, db, issue_payload  # noqa: F401


def make_issue(db, category, status=S.OPEN, **kw):
    issue = Issue(title="Some issue", description="Some long description", category_id=category.id,
                  campus_id=1, creator_id=1, status=status, priority="low", **kw)
    db.add(issue)
    db.commit()
    return issue


VALID = [(S.OPEN, S.ACKNOWLEDGED), (S.ACKNOWLEDGED, S.IN_PROGRESS), (S.IN_PROGRESS, S.RESOLVED),
         (S.RESOLVED, S.CLOSED), (S.RESOLVED, S.OPEN)]
INVALID = [(S.OPEN, S.IN_PROGRESS), (S.OPEN, S.CLOSED), (S.IN_PROGRESS, S.CLOSED),
           (S.IN_PROGRESS, S.OPEN), (S.RESOLVED, S.IN_PROGRESS),
           (S.CLOSED, S.OPEN), (S.CLOSED, S.IN_PROGRESS), (S.CLOSED, S.RESOLVED)]


@pytest.mark.parametrize("cur,new", VALID)
def test_valid_transitions(cur, new):
    assert can_transition(cur, new)


@pytest.mark.parametrize("cur,new", INVALID)
def test_invalid_transitions(cur, new):
    assert not can_transition(cur, new)


def test_closed_is_final():
    assert ALLOWED_TRANSITIONS[S.CLOSED] == set()


def test_status_change_writes_history_and_timestamps(db, category):
    issue = make_issue(db, category)
    apply_status_change(db, issue, S.ACKNOWLEDGED, actor_id=9, note="We have received your report")
    apply_status_change(db, issue, S.IN_PROGRESS, actor_id=9, note="Work has started")
    apply_status_change(db, issue, S.RESOLVED, actor_id=9, note="The reported issue is fixed")
    assert issue.status == S.RESOLVED and issue.resolved_at is not None
    rows = crud.list_history(db, issue.id)
    assert [(r.old_status, r.new_status, r.changed_by_id) for r in rows] == [
        (S.OPEN, S.ACKNOWLEDGED, 9), (S.ACKNOWLEDGED, S.IN_PROGRESS, 9), (S.IN_PROGRESS, S.RESOLVED, 9)]
    assert rows[0].note == "We have received your report"


def test_reopen_clears_resolved_at(db, category):
    issue = make_issue(db, category, status=S.IN_PROGRESS)
    apply_status_change(db, issue, S.RESOLVED, actor_id=1, note="Resolved after repair")
    apply_status_change(db, issue, S.OPEN, actor_id=1, allow_owner_reopen=True)
    assert issue.resolved_at is None


def test_invalid_transition_is_atomic_no_history_no_change(db, category):
    issue = make_issue(db, category)
    with pytest.raises(HTTPException) as exc:
        apply_status_change(db, issue, S.RESOLVED, actor_id=1)
    assert exc.value.status_code == 409
    assert db.get(Issue, issue.id).status == S.OPEN
    assert db.query(StatusHistory).count() == 0


def test_close_from_open_requires_note(db, category):
    issue = make_issue(db, category)
    with pytest.raises(HTTPException) as exc:
        apply_status_change(db, issue, S.CLOSED, actor_id=1)
    assert exc.value.status_code == 409
    apply_status_change(db, issue, S.ACKNOWLEDGED, actor_id=1)
    apply_status_change(db, issue, S.IN_PROGRESS, actor_id=1)
    apply_status_change(db, issue, S.RESOLVED, actor_id=1, note="Issue fixed by campus")
    apply_status_change(db, issue, S.CLOSED, actor_id=1)
    assert issue.status == S.CLOSED and issue.closed_at is not None


def test_same_status_rejected(db, category):
    issue = make_issue(db, category)
    with pytest.raises(HTTPException):
        apply_status_change(db, issue, S.OPEN, actor_id=1)


# ---------- via API ----------
def test_api_status_flow_and_history(client, acting, category):
    created = client.post("/issues", json=issue_payload(category.id)).json()
    iid = created["id"]
    acting(user_id=2, role=Role.CAMPUS_ADMIN, campus_id=1)
    r = client.patch(f"/issues/{iid}/status", json={"new_status": "acknowledged"})
    assert r.status_code == 200 and r.json()["status"] == "acknowledged"
    r = client.patch(f"/issues/{iid}/status", json={"new_status": "in_progress"})
    assert r.status_code == 200 and r.json()["status"] == "in_progress"
    bad = client.patch(f"/issues/{iid}/status", json={"new_status": "closed"})
    assert bad.status_code == 409
    unknown = client.patch(f"/issues/{iid}/status", json={"new_status": "banana"})
    assert unknown.status_code == 422
    hist = client.get(f"/issues/{iid}/history").json()
    assert [(h["old_status"], h["new_status"]) for h in hist] == [
        (None, "open"), ("open", "acknowledged"), ("acknowledged", "in_progress")]


def test_anonymous_issue_hides_creator_in_history(client, acting, category):
    iid = client.post("/issues", json=issue_payload(category.id, is_anonymous=True)).json()["id"]
    acting(user_id=2, role=Role.CAMPUS_ADMIN, campus_id=1)
    assert client.get(f"/issues/{iid}/history").json()[0]["changed_by_id"] is None
    acting(user_id=1)  # owner
    assert client.get(f"/issues/{iid}/history").json()[0]["changed_by_id"] is None


# ---------- close_resolved script ----------
def test_close_resolved_dry_run_and_real(db, category):
    old = make_issue(db, category, status=S.RESOLVED, resolved_at=utcnow() - timedelta(days=10))
    recent = make_issue(db, category, status=S.RESOLVED, resolved_at=utcnow() - timedelta(days=2))
    assert close_resolved_issues(db, days=7, dry_run=True) == [old.id]
    assert db.get(Issue, old.id).status == S.RESOLVED  # dry-run ne kuch nahi badla
    assert close_resolved_issues(db, days=7) == [old.id]
    assert db.get(Issue, old.id).status == S.CLOSED
    assert db.get(Issue, recent.id).status == S.RESOLVED
    last = crud.list_history(db, old.id)[-1]
    assert last.changed_by_id is None and last.new_status == S.CLOSED
