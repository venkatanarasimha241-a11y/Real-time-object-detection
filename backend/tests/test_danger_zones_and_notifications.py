"""Tests for Danger Zone detection, person proximity alerts, targeted notifications, and VAPID push config."""

from __future__ import annotations

import cv2
import numpy as np

from ai.recognition.danger_detector import OpenCVDangerZoneDetector, is_person_near_hazard
from backend.tests.conftest import SyncASGIClient, encode_image_to_data_url, get_auth_headers
from scripts.generate_demo_dataset import create_synthetic_portrait


def test_danger_zone_detector_detects_fire_and_proximity() -> None:
    detector = OpenCVDangerZoneDetector()
    frame = np.full((360, 480, 3), 210, dtype=np.uint8)
    # Draw bright orange/red fire patch beside center
    cv2.rectangle(frame, (260, 120), (410, 290), (0, 140, 255), -1)
    cv2.circle(frame, (335, 210), 42, (20, 210, 255), -1)

    hazards = detector.detect(frame)
    assert len(hazards) >= 1
    assert "Fire" in hazards[0].hazard_type

    # Person standing right next to fire triggers proximity
    near, dist = is_person_near_hazard((160, 130, 90, 110), hazards[0].bbox, 480, 360)
    assert near is True
    assert dist <= 0.22


def test_targeted_notifications_not_broadcast_to_unrelated_departments(
    client: SyncASGIClient,
    sample_face_data_url: str,
) -> None:
    admin_headers = get_auth_headers(client, "admin@campus.edu", "Admin@123")
    cse_headers = get_auth_headers(client, "cse.admin@campus.edu", "Dept@123")
    ece_headers = get_auth_headers(client, "ece.admin@campus.edu", "Dept@123")

    # Enroll CSE student
    reg = client.post(
        "/api/persons",
        headers=admin_headers,
        json={
            "college_id": "24CSE888",
            "name": "Sita Ram",
            "email": "sita.ram@campus.edu",
            "phone_number": "+91 98888 77777",
            "role": "Student",
            "department_id": "dept-cse",
            "status": "ACTIVE",
            "face_images": [sample_face_data_url],
            "consent_confirmed": True,
        },
    )
    assert reg.status_code == 201

    # Detect CSE student in frame alongside a simulated Fire danger zone
    face_img = create_synthetic_portrait(11, "SITA", (175, 196, 224))
    scene = np.full((360, 640, 3), 220, dtype=np.uint8)
    scene[:, :360] = face_img
    # Bright fire right next to the person
    cv2.rectangle(scene, (370, 100), (590, 310), (0, 130, 255), -1)
    cv2.circle(scene, (480, 205), 55, (15, 220, 255), -1)
    scene_b64 = encode_image_to_data_url(scene)

    proc = client.post(
        "/api/detections/process",
        headers=admin_headers,
        json={
            "camera_id": "cam-main-gate",
            "frame_base64": scene_b64,
            "frame_index": 0,
            "force_recognize": True,
            "detect_objects": False,
            "detect_danger_zones": True,
        },
    )
    assert proc.status_code == 200, proc.text
    body = proc.json()
    assert body["danger_zones_detected"] >= 1
    assert any(hz["person_nearby"] for hz in body["danger_zones"])

    # CSE admin receives the targeted notification for Sita Ram, ECE admin does NOT
    cse_notifs = client.get("/api/notifications", headers=cse_headers).json()
    ece_notifs = client.get("/api/notifications", headers=ece_headers).json()
    assert any("Sita Ram" in n["message"] for n in cse_notifs)
    assert not any("Sita Ram" in n["message"] for n in ece_notifs)


def test_vapid_push_config_and_subscription_never_leaks_private_key(
    client: SyncASGIClient,
) -> None:
    headers = get_auth_headers(client, "security@campus.edu", "Security@123")
    cfg = client.get("/api/notifications/push-config", headers=headers)
    assert cfg.status_code == 200
    body = cfg.json()
    assert "vapid_public_key" in body
    assert "private" not in str(body).lower()

    sub = client.post(
        "/api/notifications/subscribe",
        headers=headers,
        json={
            "endpoint": "https://fcm.googleapis.com/fcm/send/demo-endpoint-123",
            "keys": {"p256dh": "demo", "auth": "demo"},
        },
    )
    assert sub.status_code == 201
    assert sub.json()["status"] == "subscribed"

    # Test notification targets ONLY the calling user
    test_notif = client.post("/api/notifications/test", headers=headers)
    assert test_notif.status_code == 200
    assert test_notif.json()["target_user_id"] == "user-security"

    cse_headers = get_auth_headers(client, "cse.admin@campus.edu", "Dept@123")
    cse_list = client.get("/api/notifications", headers=cse_headers).json()
    assert not any(n["id"] == test_notif.json()["id"] for n in cse_list)

    read_all = client.post("/api/notifications/read-all", headers=headers)
    assert read_all.status_code == 200
    assert read_all.json()["marked_read"] >= 1
