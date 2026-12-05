"""Authentication and Role-Based Access Control (RBAC) tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.tests.conftest import get_auth_headers


def test_health_and_login_flow(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["ai_detector_ready"] is True

    # Invalid login
    bad = client.post("/api/auth/login", json={"email": "admin@campus.edu", "password": "wrong"})
    assert bad.status_code == 401

    # Valid login + /me + logout
    headers = get_auth_headers(client, "admin@campus.edu", "Admin@123")
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role"] == "SUPER_ADMIN"

    out = client.post("/api/auth/logout", headers=headers)
    assert out.status_code == 200


def test_role_permissions_and_department_isolation(client: TestClient) -> None:
    cse_headers = get_auth_headers(client, "cse.admin@campus.edu", "Dept@123")
    sec_headers = get_auth_headers(client, "security@campus.edu", "Security@123")

    # Unauthenticated blocked
    assert client.get("/api/persons").status_code == 401

    # CSE admin cannot view ECE department data
    ece_query = client.get("/api/persons?department_id=dept-ece", headers=cse_headers)
    assert ece_query.status_code == 403

    ece_summary = client.get("/api/dashboard/summary?department_id=dept-ece", headers=cse_headers)
    assert ece_summary.status_code == 403

    # CSE admin can view own department
    cse_summary = client.get("/api/dashboard/summary", headers=cse_headers)
    assert cse_summary.status_code == 200
    assert cse_summary.json()["department_code"] == "CSE"

    # Security officer cannot access biometric directory or register persons
    assert client.get("/api/persons", headers=sec_headers).status_code == 403
    assert client.put("/api/settings", json={"frame_skip": 4}, headers=sec_headers).status_code == 403
