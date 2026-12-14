from app.core.constants import Role
from app.models.category import Category
from tests.helpers_issue import acting, category, client, db, issue_payload  # noqa: F401


def create(client, category, **kw):
    return client.post("/issues", json=issue_payload(category.id, **kw))


# ---------- create ----------
def test_create_issue_success(client, category):
    r = create(client, category)
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "open" and body["priority"] == "low"
    assert body["creator_id"] == 1 and body["campus_id"] == 1
    assert body["category_name"] == "Hostel"
    hist = client.get(f"/issues/{body['id']}/history").json()
    assert len(hist) == 1 and hist[0]["old_status"] is None and hist[0]["new_status"] == "open"


def test_urgent_category_sets_initial_priority(client, db):
    cat = Category(name="Safety")
    db.add(cat)
    db.commit()
    response = create(client, cat)
    assert response.status_code == 201
    assert response.json()["priority"] == "critical"


def test_create_rejects_invalid_payload(client, category):
    assert create(client, category, title="abc").status_code == 422
    assert create(client, category, description="short").status_code == 422
    assert client.post("/issues", json={"title": "Valid title"}).status_code == 422


def test_create_rejects_protected_fields(client, category):
    for field, value in [("status", "closed"), ("creator_id", 5), ("priority", "critical")]:
        assert create(client, category, **{field: value}).status_code == 422
    assert create(client, category, campus_id=99).status_code == 403


def test_create_invalid_or_inactive_category(client, db, category):
    assert client.post("/issues", json=issue_payload(999)).status_code == 422
    category.is_active = False
    db.commit()
    assert create(client, category).status_code == 422


def test_create_requires_auth(client, category):
    from app.api.dependencies import get_current_user
    client.app.dependency_overrides.pop(get_current_user)
    assert create(client, category).status_code == 401


# ---------- list / filter / pagination ----------
def test_list_pagination_and_filters(client, acting, category):
    for i in range(5):
        create(client, category, title=f"Issue number {i}")
    page1 = client.get("/issues", params={"page_size": 2, "page": 1}).json()
    assert page1["total"] == 5 and page1["total_pages"] == 3 and len(page1["items"]) == 2
    assert client.get("/issues", params={"page_size": 2, "page": 3}).json()["items"].__len__() == 1
    assert client.get("/issues", params={"search": "number 3"}).json()["total"] == 1
    assert client.get("/issues", params={"status": "closed"}).json()["total"] == 0
    assert client.get("/issues", params={"category_id": category.id}).json()["total"] == 5
    assert client.get("/issues", params={"status": "nope"}).status_code == 400
    assert client.get("/issues", params={"sort": "nope"}).status_code == 400
    assert client.get("/issues", params={"page_size": 1000}).status_code == 422


def test_sort_by_priority(client, db, category):
    safety = Category(name="Safety")
    db.add(safety)
    db.commit()
    create(client, category, title="Low priority one")
    create(client, safety, title="Safety issue here")
    items = client.get("/issues", params={"sort": "priority"}).json()["items"]
    assert items[0]["title"] == "Safety issue here"


def test_campus_scope_on_list_and_detail(client, acting, category):
    acting(user_id=1, campus_id=1)
    own = create(client, category).json()["id"]
    acting(user_id=2, campus_id=2)
    other = create(client, category, title="Campus two issue").json()["id"]

    acting(user_id=1, campus_id=1)
    assert [i["id"] for i in client.get("/issues").json()["items"]] == [own]
    assert client.get(f"/issues/{other}").status_code == 404
    # student campus_id filter se scope bypass nahi kar sakta
    assert client.get("/issues", params={"campus_id": 2}).json()["total"] == 1

    acting(user_id=9, role=Role.ORG_ADMIN, campus_id=1)
    assert client.get("/issues").json()["total"] == 2
    assert client.get("/issues", params={"campus_id": 2}).json()["total"] == 1
    assert client.get(f"/issues/{other}").status_code == 200


def test_my_issues(client, acting, category):
    create(client, category)
    acting(user_id=2, campus_id=1)
    create(client, category, title="Second user issue")
    mine = client.get("/issues/mine").json()
    assert mine["total"] == 1 and mine["items"][0]["creator_id"] == 2


def test_issue_not_found(client):
    assert client.get("/issues/12345").status_code == 404


# ---------- anonymous ----------
def test_anonymous_issue_hides_creator(client, acting, category):
    iid = create(client, category, is_anonymous=True).json()["id"]
    owner_view = client.get(f"/issues/{iid}").json()
    assert owner_view["creator_id"] is None and owner_view["is_reporter"] is True
    acting(user_id=2, campus_id=1)
    assert client.get(f"/issues/{iid}").json()["creator_id"] is None
    assert client.get("/issues").json()["items"][0]["creator_id"] is None
    acting(user_id=3, role=Role.CAMPUS_ADMIN, campus_id=1)
    assert client.get(f"/issues/{iid}").json()["creator_id"] is None


# ---------- update ----------
def test_owner_can_edit_open_issue(client, category):
    iid = create(client, category).json()["id"]
    r = client.patch(f"/issues/{iid}", json={"title": "Updated title here"})
    assert r.status_code == 200 and r.json()["title"] == "Updated title here"
    assert client.patch(f"/issues/{iid}", json={}).status_code == 400
    assert client.patch(f"/issues/{iid}", json={"status": "closed"}).status_code == 422


def test_non_owner_cannot_edit(client, acting, category):
    iid = create(client, category).json()["id"]
    acting(user_id=2, campus_id=1)
    assert client.patch(f"/issues/{iid}", json={"title": "Hacked title"}).status_code == 403


def test_cannot_edit_after_in_progress(client, acting, category):
    iid = create(client, category).json()["id"]
    acting(user_id=2, role=Role.CAMPUS_ADMIN, campus_id=1)
    assert client.patch(f"/issues/{iid}/status", json={"new_status": "acknowledged"}).status_code == 200
    assert client.patch(f"/issues/{iid}/status", json={"new_status": "in_progress"}).status_code == 200
    acting(user_id=1, campus_id=1)
    assert client.patch(f"/issues/{iid}", json={"title": "Too late now"}).status_code == 409


# ---------- permissions on status / priority ----------
def test_student_cannot_change_status_or_priority(client, category):
    iid = create(client, category).json()["id"]
    assert client.patch(f"/issues/{iid}/status", json={"new_status": "acknowledged"}).status_code == 403
    assert client.patch(f"/issues/{iid}/priority", json={"priority": "high"}).status_code == 403


def test_campus_admin_scope(client, acting, category):
    iid = create(client, category).json()["id"]
    acting(user_id=2, role=Role.CAMPUS_ADMIN, campus_id=2)  # dusre campus ka admin
    assert client.patch(f"/issues/{iid}/status", json={"new_status": "acknowledged"}).status_code == 404
    acting(user_id=3, role=Role.CAMPUS_ADMIN, campus_id=1)
    assert client.patch(f"/issues/{iid}/priority", json={"priority": "high"}).json()["priority"] == "high"
    assert client.patch(f"/issues/{iid}/priority", json={"priority": "urgent"}).status_code == 422


def test_recalculate_priority_and_frozen_when_resolved(client, acting, category):
    iid = create(client, category).json()["id"]
    acting(user_id=2, role=Role.CAMPUS_ADMIN, campus_id=1)
    assert client.post(f"/issues/{iid}/recalculate-priority").json()["priority"] == "low"
    client.patch(f"/issues/{iid}/status", json={"new_status": "acknowledged"})
    client.patch(f"/issues/{iid}/status", json={"new_status": "in_progress"})
    client.patch(f"/issues/{iid}/status", json={"new_status": "resolved", "note": "Repaired the issue"})
    assert client.post(f"/issues/{iid}/recalculate-priority").status_code == 409


# ---------- categories ----------
def test_categories_list_and_create_permissions(client, acting, category):
    assert [c["name"] for c in client.get("/issues/categories").json()] == ["Hostel"]
    assert client.post("/issues/categories", json={"name": "Mess"}).status_code == 403
    acting(user_id=9, role=Role.ORG_ADMIN, campus_id=1)
    assert client.post("/issues/categories", json={"name": "Mess"}).status_code == 422
    assert client.post("/issues/categories", json={"name": "Safety"}).status_code == 201
    assert client.post("/issues/categories", json={"name": "Safety"}).status_code == 409
