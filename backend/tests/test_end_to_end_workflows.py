"""End-to-end tests covering registration, recognition -> department event, and unrecognized -> alert."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.tests.conftest import get_auth_headers


def test_person_registration_strips_embeddings_and_recognizes_to_department(
    client: TestClient, sample_face_data_url: str
) -> None:
    admin_headers = get_auth_headers(client, "admin@campus.edu", "Admin@123")

    # Register authorized student in ECE
    reg = client.post(
        "/api/persons",
        headers=admin_headers,
        json={
            "college_id": "24ECE999",
            "name": "Kavya Krishnan",
            "email": "kavya.krishnan@campus.edu",
            "phone_number": "+91 90000 11111",
            "role": "Student",
            "department_id": "dept-ece",
            "status": "ACTIVE",
            "face_images": [sample_face_data_url],
            "consent_confirmed": True,
        },
    )
    assert reg.status_code == 201, reg.text
    reg_body = reg.json()
    assert reg_body["images_accepted"] == 1
    assert reg_body["person"]["email"] == "kavya.krishnan@campus.edu"
    assert reg_body["person"]["phone_number"] == "+91 90000 11111"
    assert "embedding" not in reg_body["person"]
    person_id = reg_body["person"]["id"]

    # Directory list must also never leak embeddings
    listing = client.get("/api/persons", headers=admin_headers)
    assert listing.status_code == 200
    for item in listing.json()["items"]:
        assert "embedding" not in item

    # Process live camera frame -> MATCHED -> ECE department event
    proc = client.post(
        "/api/detections/process",
        headers=admin_headers,
        json={
            "camera_id": "cam-main-gate",
            "frame_base64": sample_face_data_url,
            "frame_index": 0,
            "force_recognize": True,
            "detect_objects": False,
        },
    )
    assert proc.status_code == 200, proc.text
    proc_body = proc.json()
    assert proc_body["processed"] is True
    assert proc_body["faces_detected"] == 1
    result = proc_body["results"][0]
    assert result["match_status"] == "MATCHED"
    assert result["person_id"] == person_id
    assert result["department_code"] == "ECE"
    assert result["detection_id"] is not None

    # Verify department-scoped detection event appears for ECE admin
    ece_headers = get_auth_headers(client, "ece.admin@campus.edu", "Dept@123")
    ece_events = client.get("/api/dashboard/recent-events", headers=ece_headers)
    assert ece_events.status_code == 200
    assert any(ev["id"] == result["detection_id"] for ev in ece_events.json())


def test_unrecognized_person_creates_alert_and_security_resolves(
    client: TestClient, sample_face_data_url: str
) -> None:
    sec_headers = get_auth_headers(client, "security@campus.edu", "Security@123")

    # Seeded demo persons have synthetic random unit vectors orthogonal to real SFace face vectors,
    # so presenting sample_face_data_url without enrolling it yields UNRECOGNIZED.
    proc = client.post(
        "/api/detections/process",
        headers=sec_headers,
        json={
            "camera_id": "cam-main-gate",
            "frame_base64": sample_face_data_url,
            "frame_index": 0,
            "force_recognize": True,
            "detect_objects": False,
        },
    )
    assert proc.status_code == 200, proc.text
    result = proc.json()["results"][0]
    assert result["match_status"] == "UNRECOGNIZED"
    assert result["alert_id"] is not None

    # Alert appears on dashboard / alerts queue
    alerts_resp = client.get("/api/alerts?status=PENDING", headers=sec_headers)
    assert alerts_resp.status_code == 200
    assert any(a["id"] == result["alert_id"] for a in alerts_resp.json()["items"])

    # Security officer resolves alert
    resolved = client.post(
        f"/api/alerts/{result['alert_id']}/resolve",
        headers=sec_headers,
        json={"notes": "Visitor verified at reception."},
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "RESOLVED"


def test_invalid_frame_and_no_face_frame_handled_gracefully(
    client: TestClient, sample_blank_data_url: str
) -> None:
    sec_headers = get_auth_headers(client, "security@campus.edu", "Security@123")

    # No-face frame returns 200 with 0 faces
    no_face = client.post(
        "/api/detections/process",
        headers=sec_headers,
        json={
            "camera_id": "cam-main-gate",
            "frame_base64": sample_blank_data_url,
            "frame_index": 0,
            "force_recognize": True,
            "detect_objects": False,
        },
    )
    assert no_face.status_code == 200
    assert no_face.json()["faces_detected"] == 0

    # Invalid base64 frame returns clean 422
    bad_frame = client.post(
        "/api/detections/process",
        headers=sec_headers,
        json={
            "camera_id": "cam-main-gate",
            "frame_base64": "not-valid-base64-image-data",
            "frame_index": 0,
            "force_recognize": True,
        },
    )
    assert bad_frame.status_code == 422

    # Missing camera returns 404
    missing_cam = client.post(
        "/api/detections/process",
        headers=sec_headers,
        json={
            "camera_id": "nonexistent-camera",
            "frame_base64": sample_blank_data_url,
            "frame_index": 0,
            "force_recognize": True,
        },
    )
    assert missing_cam.status_code == 404


def test_custom_department_routing_notifications_settings_and_person_deletion(
    client: TestClient, sample_face_data_url: str
) -> None:
    admin_headers = get_auth_headers(client, "admin@campus.edu", "Admin@123")

    # 1. Create a new configurable department
    dept_resp = client.post(
        "/api/departments",
        headers=admin_headers,
        json={"name": "Artificial Intelligence & Data Science", "code": "AIDS", "status": "ACTIVE"},
    )
    assert dept_resp.status_code == 201, dept_resp.text
    dept_id = dept_resp.json()["id"]

    # 2. Register person in the new department
    reg = client.post(
        "/api/persons",
        headers=admin_headers,
        json={
            "college_id": "24AIDS007",
            "name": "Neha Kulkarni",
            "role": "Faculty",
            "department_id": dept_id,
            "status": "ACTIVE",
            "face_images": [sample_face_data_url],
            "consent_confirmed": True,
        },
    )
    assert reg.status_code == 201, reg.text
    person_id = reg.json()["person"]["id"]

    # 3. Recognize person -> routed dynamically to AIDS department
    proc = client.post(
        "/api/detections/process",
        headers=admin_headers,
        json={
            "camera_id": "cam-main-gate",
            "frame_base64": sample_face_data_url,
            "frame_index": 0,
            "force_recognize": True,
            "detect_objects": False,
        },
    )
    assert proc.status_code == 200
    assert proc.json()["results"][0]["department_code"] == "AIDS"

    # 4. Dashboard statistics & notifications reflect the routed event
    stats = client.get(f"/api/dashboard/statistics?department_id={dept_id}", headers=admin_headers)
    assert stats.status_code == 200
    assert stats.json()["by_department"][0]["faculty_recognized"] >= 1

    notifs = client.get("/api/notifications", headers=admin_headers)
    assert notifs.status_code == 200
    assert len(notifs.json()) >= 1
    first_notif_id = notifs.json()[0]["id"]
    mark_read = client.patch(f"/api/notifications/{first_notif_id}/read", headers=admin_headers)
    assert mark_read.status_code == 200
    assert mark_read.json()["status"] == "READ"

    # 5. Super Admin updates runtime AI settings
    upd_settings = client.put(
        "/api/settings",
        headers=admin_headers,
        json={"frame_skip": 3, "face_match_threshold": 0.48},
    )
    assert upd_settings.status_code == 200
    assert upd_settings.json()["frame_skip"] == 3
    assert upd_settings.json()["face_match_threshold"] == 0.48

    # 6. Deleting person removes biometric profile and invalidates matching cache
    deleted = client.delete(f"/api/persons/{person_id}", headers=admin_headers)
    assert deleted.status_code == 200
    proc_after = client.post(
        "/api/detections/process",
        headers=admin_headers,
        json={
            "camera_id": "cam-main-gate",
            "frame_base64": sample_face_data_url,
            "frame_index": 0,
            "force_recognize": True,
            "detect_objects": False,
        },
    )
    assert proc_after.status_code == 200
    assert proc_after.json()["results"][0]["match_status"] == "UNRECOGNIZED"


def test_duplicate_person_registration_blocked_and_advanced_filters(
    client: TestClient, sample_face_data_url: str
) -> None:
    admin_headers = get_auth_headers(client, "admin@campus.edu", "Admin@123")

    first = client.post(
        "/api/persons",
        headers=admin_headers,
        json={
            "college_id": "24CSE501",
            "name": "Divya Nair",
            "email": "divya.nair@campus.edu",
            "phone_number": "+91 91234 56789",
            "role": "Student",
            "department_id": "dept-cse",
            "status": "ACTIVE",
            "face_images": [sample_face_data_url],
            "consent_confirmed": True,
        },
    )
    assert first.status_code == 201, first.text

    # Duplicate College ID blocked
    dup_id = client.post(
        "/api/persons",
        headers=admin_headers,
        json={
            "college_id": "24CSE501",
            "name": "Other Name",
            "email": "other@campus.edu",
            "phone_number": "+91 99999 00000",
            "role": "Student",
            "department_id": "dept-cse",
            "status": "ACTIVE",
            "face_images": [sample_face_data_url],
            "consent_confirmed": True,
        },
    )
    assert dup_id.status_code == 409

    # Duplicate Email blocked
    dup_email = client.post(
        "/api/persons",
        headers=admin_headers,
        json={
            "college_id": "24CSE502",
            "name": "Other Name",
            "email": "divya.nair@campus.edu",
            "phone_number": "+91 99999 00001",
            "role": "Student",
            "department_id": "dept-cse",
            "status": "ACTIVE",
            "face_images": [sample_face_data_url],
            "consent_confirmed": True,
        },
    )
    assert dup_email.status_code == 409

    # Duplicate Phone Number blocked
    dup_phone = client.post(
        "/api/persons",
        headers=admin_headers,
        json={
            "college_id": "24CSE503",
            "name": "Other Name",
            "email": "unique@campus.edu",
            "phone_number": "+91 91234 56789",
            "role": "Student",
            "department_id": "dept-cse",
            "status": "ACTIVE",
            "face_images": [sample_face_data_url],
            "consent_confirmed": True,
        },
    )
    assert dup_phone.status_code == 409

    # Duplicate Face under a brand-new College ID/Email/Phone blocked
    dup_face = client.post(
        "/api/persons",
        headers=admin_headers,
        json={
            "college_id": "24CSE504",
            "name": "Clone Attempt",
            "email": "clone@campus.edu",
            "phone_number": "+91 99999 00002",
            "role": "Student",
            "department_id": "dept-cse",
            "status": "ACTIVE",
            "face_images": [sample_face_data_url],
            "consent_confirmed": True,
        },
    )
    assert dup_face.status_code == 409

    # Advanced filter check on detections
    det_res = client.get(
        "/api/detections?department_id=dept-cse&status=MATCHED&search=nonexistent",
        headers=admin_headers,
    )
    assert det_res.status_code == 200
    assert det_res.json()["total"] == 0

    # Export Sheets (.xlsx) returns valid Excel workbook
    xlsx_res = client.get("/api/detections/export/sheets", headers=admin_headers)
    assert xlsx_res.status_code == 200
    assert "spreadsheetml.sheet" in xlsx_res.headers["content-type"]
    assert xlsx_res.content[:2] == b"PK"
