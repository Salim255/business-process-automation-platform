from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text

from app.bootstrap import bootstrap
from app.infrastructure.database.models import (
    ApprovalDecision,
    ExecutionEvent,
    Session,
    User,
    WorkflowInstance,
    now,
)
from app.infrastructure.database.session import SessionLocal
from app.main import app

PASSWORD = "Synthetic-test-password-2026"


def sign_in(client, email):
    response = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    user = response.json()
    client.headers["X-CSRF-Token"] = client.cookies["bpa_csrf"]
    client.headers["X-Organization-ID"] = user["organizations"][0]["id"]
    return user


def post(client, path, body=None):
    response = client.post("/api/v1" + path, json=body or {})
    assert response.status_code in (200, 201), response.text
    return response.json()


def setup(client):
    with SessionLocal.begin() as db:
        bootstrap(db, "Synthetic Engineering", "admin@example.test", "Alex Admin", PASSWORD)
    admin = sign_in(client, "admin@example.test")
    manager = post(
        client,
        "/users",
        {
            "email": "manager@example.test",
            "name": "Morgan Manager",
            "password": PASSWORD,
            "roles": ["manager"],
        },
    )
    employee = post(
        client,
        "/users",
        {
            "email": "employee@example.test",
            "name": "Elliot Employee",
            "password": PASSWORD,
            "roles": ["employee"],
        },
    )
    dep = post(client, "/departments", {"name": "Engineering", "manager_id": manager["member_id"]})
    post(client, f"/departments/{dep['id']}/members", {"member_id": employee["member_id"]})
    assert (
        client.put(
            "/api/v1/reporting-relationships",
            json={"employee_id": employee["member_id"], "manager_id": manager["member_id"]},
        ).status_code
        == 200
    )
    form = post(
        client,
        "/forms",
        {
            "name": "Purchase request",
            "schema": {
                "fields": [{"key": "item", "label": "Item", "type": "short_text", "required": True}]
            },
        },
    )
    post(client, f"/forms/{form['version_id']}/publish")
    workflow = post(
        client,
        "/workflows",
        {
            "name": "Purchase approval",
            "form_version_id": form["version_id"],
            "structure": {
                "activities": [
                    {"key": "start", "type": "start", "label": "Start"},
                    {
                        "key": "approval",
                        "type": "approval",
                        "label": "Manager approval",
                        "assignee": "department_manager",
                    },
                    {"key": "end", "type": "end", "label": "End"},
                ],
                "transitions": [
                    {"source": "start", "target": "approval"},
                    {"source": "approval", "target": "end"},
                ],
            },
        },
    )
    post(client, f"/workflows/{workflow['version_id']}/publish")
    return admin, manager, employee, dep, form, workflow


def draft(client, dep, workflow, values=None):
    return post(
        client,
        "/requests",
        {
            "department_id": dep["id"],
            "workflow_version_id": workflow["version_id"],
            "title": "Laptop for engineering",
            "description": "Development laptop",
            "amount": "1200.00",
            "currency": "EUR",
            "justification": "Replace aging equipment",
            "form_values": values if values is not None else {"item": "Laptop"},
        },
    )


@pytest.mark.parametrize("outcome", ["approved", "rejected"])
def test_purchase_end_to_end_and_persistence(client, outcome):
    admin, manager, employee, dep, form, workflow = setup(client)
    sign_in(client, "employee@example.test")
    r = draft(client, dep, workflow)
    assert post(client, f"/requests/{r['id']}/submit")["status"] == "under_review"
    sign_in(client, "manager@example.test")
    tasks = client.get("/api/v1/tasks?status=pending").json()["items"]
    assert len(tasks) == 1
    task = tasks[0]
    result = post(
        client,
        f"/tasks/{task['id']}/decisions",
        {"outcome": outcome, "reason": "Budget unavailable" if outcome == "rejected" else ""},
    )
    assert result["status"] == "completed"
    assert (
        client.post(f"/api/v1/tasks/{task['id']}/decisions", json={"outcome": outcome}).status_code
        == 409
    )
    sign_in(client, "employee@example.test")
    assert client.get(f"/api/v1/requests/{r['id']}").json()["status"] == outcome
    execution = client.get(f"/api/v1/executions/{task['instance_id']}").json()
    assert execution["status"] == "completed" and execution["outcome"] == outcome
    assert len(execution["events"]) == 8
    assert outcome in client.get("/api/v1/notifications").json()[0]["message"]
    with TestClient(app) as restarted:
        sign_in(restarted, "employee@example.test")
        assert restarted.get(f"/api/v1/requests/{r['id']}").json()["status"] == outcome
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(ApprovalDecision)) == 1
        assert db.scalar(select(func.count()).select_from(ExecutionEvent)) == 8


def test_auth_csrf_logout_expiry_disabled_and_rate_limit(client):
    setup(client)
    assert (
        client.post(
            "/api/v1/auth/login", json={"email": "admin@example.test", "password": "wrong"}
        ).status_code
        == 401
    )
    sign_in(client, "admin@example.test")
    csrf = client.headers.pop("X-CSRF-Token")
    assert client.post("/api/v1/departments", json={"name": "Blocked"}).status_code == 403
    client.headers["X-CSRF-Token"] = csrf
    post(client, "/auth/logout")
    assert client.get("/api/v1/auth/me").status_code == 401
    sign_in(client, "admin@example.test")
    with SessionLocal.begin() as db:
        for session in db.scalars(select(Session)):
            session.expires_at = now() - timedelta(seconds=1)
    assert client.get("/api/v1/auth/me").status_code == 401
    with SessionLocal.begin() as db:
        db.scalar(select(User).where(User.email == "employee@example.test")).active = False
    assert (
        client.post(
            "/api/v1/auth/login", json={"email": "employee@example.test", "password": PASSWORD}
        ).status_code
        == 401
    )
    for _ in range(25):
        response = client.post(
            "/api/v1/auth/login", json={"email": "missing@example.test", "password": "wrong"}
        )
    assert response.status_code == 429


def test_role_tenant_and_assignment_enforcement(client):
    admin, manager, employee, dep, form, workflow = setup(client)
    with SessionLocal.begin() as db:
        other, _ = bootstrap(db, "Other tenant", "other@example.test", "Other Admin", PASSWORD)
        other_id = str(other.id)
    sign_in(client, "employee@example.test")
    assert client.post("/api/v1/departments", json={"name": "Forbidden"}).status_code == 403
    assert client.get("/api/v1/audit").status_code == 403
    r = draft(client, dep, workflow)
    post(client, f"/requests/{r['id']}/submit")
    sign_in(client, "admin@example.test")
    task = client.get(f"/api/v1/requests/{r['id']}").json()["tasks"][0]
    assert (
        client.post(
            f"/api/v1/tasks/{task['id']}/decisions", json={"outcome": "approved"}
        ).status_code
        == 403
    )
    client.headers["X-Organization-ID"] = other_id
    assert client.get("/api/v1/requests").status_code == 403
    sign_in(client, "other@example.test")
    assert client.get(f"/api/v1/requests/{r['id']}").status_code == 404
    assert client.get(f"/api/v1/forms/{form['version_id']}").status_code == 404
    assert (
        client.post(
            "/api/v1/departments", json={"name": "Bad manager", "manager_id": manager["member_id"]}
        ).status_code
        == 404
    )


def test_missing_manager_and_self_approval(client):
    admin, manager, employee, dep, form, workflow = setup(client)
    assert (
        client.put(
            "/api/v1/departments/" + dep["id"], json={"name": "Engineering", "version": 1}
        ).status_code
        == 200
    )
    sign_in(client, "employee@example.test")
    r = draft(client, dep, workflow)
    assert client.post(f"/api/v1/requests/{r['id']}/submit").status_code == 422
    sign_in(client, "admin@example.test")
    post(client, f"/departments/{dep['id']}/members", {"member_id": manager["member_id"]})
    assert (
        client.put(
            "/api/v1/departments/" + dep["id"],
            json={"name": "Engineering", "manager_id": manager["member_id"], "version": 2},
        ).status_code
        == 200
    )
    sign_in(client, "manager@example.test")
    r = draft(client, dep, workflow)
    assert client.post(f"/api/v1/requests/{r['id']}/submit").status_code == 422
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(WorkflowInstance)) == 0


def test_published_versions_immutable_and_form_validation(client):
    admin, manager, employee, dep, form, workflow = setup(client)
    assert (
        client.put(
            "/api/v1/forms/" + form["version_id"],
            json={"name": "changed", "schema": {"fields": []}},
        ).status_code
        == 409
    )
    assert (
        client.put(
            "/api/v1/workflows/" + workflow["version_id"],
            json={
                "name": "changed",
                "form_version_id": form["version_id"],
                "structure": workflow["structure"],
            },
        ).status_code
        == 409
    )
    revision = post(client, f"/forms/{form['version_id']}/revise")
    assert revision["number"] == 2 and revision["status"] == "draft"
    sign_in(client, "employee@example.test")
    r = draft(client, dep, workflow, {})
    assert client.post(f"/api/v1/requests/{r['id']}/submit").status_code == 422
    with SessionLocal.begin() as db:
        with pytest.raises(Exception):
            with db.begin_nested():
                db.execute(text("UPDATE form_versions SET schema='{}' WHERE status='published'"))


def test_hierarchy_cycles_and_optimistic_version(client):
    admin, manager, employee, dep, form, workflow = setup(client)
    child = post(client, "/departments", {"name": "Platform", "parent_id": dep["id"]})
    assert (
        client.put(
            "/api/v1/departments/" + dep["id"],
            json={"name": "Engineering", "parent_id": child["id"], "version": 1},
        ).status_code
        == 422
    )
    assert (
        client.put(
            "/api/v1/departments/" + dep["id"], json={"name": "Engineering", "version": 99}
        ).status_code
        == 409
    )
    assert (
        client.put(
            "/api/v1/reporting-relationships",
            json={"employee_id": manager["member_id"], "manager_id": manager["member_id"]},
        ).status_code
        == 422
    )


def test_concurrent_conflicting_decisions(client):
    admin, manager, employee, dep, form, workflow = setup(client)
    sign_in(client, "employee@example.test")
    r = draft(client, dep, workflow)
    post(client, f"/requests/{r['id']}/submit")
    sign_in(client, "manager@example.test")
    task = client.get("/api/v1/tasks").json()["items"][0]
    cookies = dict(client.cookies)
    headers = dict(client.headers)

    def decide(outcome):
        with TestClient(app, cookies=cookies, headers=headers) as c:
            return c.post(
                f"/api/v1/tasks/{task['id']}/decisions",
                json={"outcome": outcome, "reason": "Concurrent test"},
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(pool.map(decide, ["approved", "rejected"]))
    assert sorted(statuses) == [200, 409]
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(ApprovalDecision)) == 1


def test_rejection_reason_cancel_and_history_append_only(client):
    admin, manager, employee, dep, form, workflow = setup(client)
    sign_in(client, "employee@example.test")
    r = draft(client, dep, workflow)
    post(client, f"/requests/{r['id']}/submit")
    sign_in(client, "manager@example.test")
    task = client.get("/api/v1/tasks").json()["items"][0]
    assert (
        client.post(
            f"/api/v1/tasks/{task['id']}/decisions", json={"outcome": "rejected", "reason": " "}
        ).status_code
        == 422
    )
    sign_in(client, "employee@example.test")
    post(client, f"/requests/{r['id']}/cancel")
    sign_in(client, "manager@example.test")
    assert (
        client.post(
            f"/api/v1/tasks/{task['id']}/decisions", json={"outcome": "approved"}
        ).status_code
        == 409
    )
    with SessionLocal.begin() as db:
        with pytest.raises(Exception):
            with db.begin_nested():
                db.execute(text("DELETE FROM execution_events"))


def test_password_change_invalidates_all_sessions(client):
    setup(client)
    sign_in(client, "employee@example.test")
    assert (
        client.post(
            "/api/v1/auth/password",
            json={"old_password": "incorrect", "new_password": "Replacement-password-2026"},
        ).status_code
        == 403
    )
    post(
        client,
        "/auth/password",
        {"old_password": PASSWORD, "new_password": "Replacement-password-2026"},
    )
    assert client.get("/api/v1/auth/me").status_code == 401
    assert (
        client.post(
            "/api/v1/auth/login", json={"email": "employee@example.test", "password": PASSWORD}
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "employee@example.test", "password": "Replacement-password-2026"},
        ).status_code
        == 200
    )


def test_draft_edit_and_multi_organization_membership(client):
    admin, manager, employee, dep, form, workflow = setup(client)
    created = post(client, "/organizations", {"name": "Second workspace"})
    me = client.get("/api/v1/auth/me").json()
    assert len(me["organizations"]) == 2
    client.headers["X-Organization-ID"] = created["id"]
    assert client.get("/api/v1/departments").json() == []
    sign_in(client, "employee@example.test")
    r = draft(client, dep, workflow)
    body = {
        key: r[key]
        for key in (
            "department_id",
            "workflow_version_id",
            "title",
            "description",
            "amount",
            "currency",
            "justification",
            "form_values",
            "version",
        )
    }
    cancelled_draft = draft(client, dep, workflow)
    post(client, f"/requests/{cancelled_draft['id']}/cancel")
    assert client.get("/api/v1/dashboard").json()["counts"]["submitted_requests"] == 0
    body["title"] = "Updated laptop request"
    assert client.put("/api/v1/requests/" + r["id"], json=body).status_code == 200
    assert client.put("/api/v1/requests/" + r["id"], json=body).status_code == 409
    post(client, f"/requests/{r['id']}/submit")
    body["version"] = 2
    assert client.put("/api/v1/requests/" + r["id"], json=body).status_code == 409


def test_persistent_login_lockout(client):
    setup(client)
    for _ in range(5):
        assert (
            client.post(
                "/api/v1/auth/login", json={"email": "employee@example.test", "password": "wrong"}
            ).status_code
            == 401
        )
    assert (
        client.post(
            "/api/v1/auth/login", json={"email": "employee@example.test", "password": PASSWORD}
        ).status_code
        == 401
    )
    with SessionLocal() as db:
        employee = db.scalar(select(User).where(User.email == "employee@example.test"))
        assert employee.failed_logins >= 5 and employee.locked_until > now()


def test_reporting_cycle_and_published_projection_immutability(client):
    _, manager, _, _, _, workflow = setup(client)
    second = post(
        client,
        "/users",
        {
            "email": "second-manager@example.test",
            "name": "Second Manager",
            "password": PASSWORD,
            "roles": ["manager"],
        },
    )
    assert (
        client.put(
            "/api/v1/reporting-relationships",
            json={"employee_id": manager["member_id"], "manager_id": second["member_id"]},
        ).status_code
        == 200
    )
    assert (
        client.put(
            "/api/v1/reporting-relationships",
            json={"employee_id": second["member_id"], "manager_id": manager["member_id"]},
        ).status_code
        == 422
    )
    from sqlalchemy.exc import IntegrityError

    with SessionLocal.begin() as db:
        with pytest.raises(IntegrityError), db.begin_nested():
            db.execute(
                text(
                    "UPDATE activity_definitions SET label='tampered' WHERE workflow_version_id=:id"
                ),
                {"id": workflow["version_id"]},
            )


def test_team_membership_management_and_safe_validation_errors(client):
    _, manager, employee, dep, form, workflow = setup(client)
    team = post(client, "/teams", {"name": "Platform"})
    post(client, f"/teams/{team['id']}/members", {"member_id": employee["member_id"]})
    assert (
        client.put(f"/api/v1/teams/{team['id']}", json={"name": "Platform Engineering"}).status_code
        == 200
    )
    assert (
        client.delete(f"/api/v1/teams/{team['id']}/members/{employee['member_id']}").status_code
        == 200
    )
    assert client.get("/api/v1/teams").json()[0]["members"] == []
    assert (
        client.delete(
            f"/api/v1/departments/{dep['id']}/members/{employee['member_id']}"
        ).status_code
        == 200
    )
    response = client.post("/api/v1/users", json={"password": "never-echo-password"})
    assert response.status_code == 422 and "never-echo-password" not in response.text
    assert "error" in response.json()
