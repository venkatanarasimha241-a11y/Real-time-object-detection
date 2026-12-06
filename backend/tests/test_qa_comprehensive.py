"""Comprehensive Software QA & Edge-Case Tests covering all remaining endpoints and error paths."""

from __future__ import annotations

from backend.tests.conftest import SyncASGIClient, get_auth_headers


def test_camera_crud_and_duplicate_guard(client: SyncASGIClient) -> None:
    admin_headers = get_auth_headers(client, "admin@campus.edu", "Admin@123")

    created = client.post(
        "/api/cameras",
        headers=admin_headers,
        json={
            "name": "Library Gate",
            "location": "Central Library",
            "type": "BROWSER_WEBCAM",
            "status": "ONLINE",
        },
    )
    assert created.status_code == 201, created.text
    cam_id = created.json()["id"]

    # Duplicate camera name + location blocked
    dup = client.post(
        "/api/cameras",
        headers=admin_headers,
        json={
            "name": "Library Gate",
            "location": "Central Library",
            "type": "BROWSER_WEBCAM",
            "status": "ONLINE",
        },
    )
    assert dup.status_code == 409

    # Update camera status
    updated = client.put(
        f"/api/cameras/{cam_id}",
        headers=admin_headers,
        json={"status": "MAINTENANCE"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "MAINTENANCE"


def test_person_update_consent_guard_and_audit_logs(
    client: SyncASGIClient,
    sample_face_data_url: str,
) -> None:
    admin_headers = get_auth_headers(client, "admin@campus.edu", "Admin@123")
    sec_headers = get_auth_headers(client, "security@campus.edu", "Security@123")

    # Missing consent rejected with 400
    no_consent = client.post(
        "/api/persons",
        headers=admin_headers,
        json={
            "college_id": "24EEE700",
            "name": "No Consent",
            "role": "Student",
            "department_id": "dept-eee",
            "status": "ACTIVE",
            "face_images": [sample_face_data_url],
            "consent_confirmed": False,
        },
    )
    assert no_consent.status_code == 400

    # Valid registration then profile update
    reg = client.post(
        "/api/persons",
        headers=admin_headers,
        json={
            "college_id": "24EEE701",
            "name": "Kiran Patel",
            "email": "kiran.patel@campus.edu",
            "phone_number": "+91 97777 66666",
            "role": "Student",
            "department_id": "dept-eee",
            "status": "ACTIVE",
            "face_images": [sample_face_data_url],
            "consent_confirmed": True,
        },
    )
    assert reg.status_code == 201
    pid = reg.json()["person"]["id"]

    upd = client.put(
        f"/api/persons/{pid}",
        headers=admin_headers,
        json={"name": "Kiran Patel Updated", "status": "INACTIVE"},
    )
    assert upd.status_code == 200
    assert upd.json()["name"] == "Kiran Patel Updated"
    assert upd.json()["status"] == "INACTIVE"
    assert "embedding" not in upd.json()

    # Audit logs accessible to Super Admin, forbidden to Security Officer
    assert client.get("/api/audit-logs", headers=sec_headers).status_code == 403
    logs_resp = client.get("/api/audit-logs?limit=20", headers=admin_headers)
    assert logs_resp.status_code == 200
    assert any(entry["action"] == "PERSON_UPDATE" for entry in logs_resp.json())


def test_alert_review_workflow_and_negative_404_responses(
    client: SyncASGIClient,
    sample_face_data_url: str,
) -> None:
    sec_headers = get_auth_headers(client, "security@campus.edu", "Security@123")

    # Trigger an unrecognized detection -> creates alert
    proc = client.post(
        "/api/detections/process",
        headers=sec_headers,
        json={
            "camera_id": "cam-main-gate",
            "frame_base64": sample_face_data_url,
            "frame_index": 0,
            "force_recognize": True,
            "detect_objects": False,
            "detect_danger_zones": False,
        },
    )
    assert proc.status_code == 200
    alert_id = proc.json()["results"][0]["alert_id"]
    assert alert_id is not None

    # Mark REVIEWED then RESOLVED
    rev = client.patch(
        f"/api/alerts/{alert_id}",
        headers=sec_headers,
        json={"status": "REVIEWED", "notes": "Checking visitor register."},
    )
    assert rev.status_code == 200
    assert rev.json()["status"] == "REVIEWED"

    res = client.post(
        f"/api/alerts/{alert_id}/resolve",
        headers=sec_headers,
        json={"notes": "Confirmed guest pass."},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "RESOLVED"

    # Clean 404 responses for non-existent resources
    assert client.get("/api/persons/does-not-exist", headers=get_auth_headers(client, "admin@campus.edu", "Admin@123")).status_code == 404
    assert client.get("/api/alerts/does-not-exist", headers=sec_headers).status_code == 404
    assert client.get("/api/detections/does-not-exist", headers=sec_headers).status_code == 404
    assert client.get("/api/cameras/does-not-exist", headers=sec_headers).status_code == 404
