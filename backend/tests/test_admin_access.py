from types import SimpleNamespace

from app.api.dependencies import get_current_user
from app.main import app


def test_student_cannot_access_admin_dashboard(client):
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=2, role="student", campus_id=1, is_active=True
    )

    response = client.get("/admin/dashboard")

    assert response.status_code == 403
    assert response.json()["detail"] == "Only org admin can view dashboard"
