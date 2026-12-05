"""Safe development & initial bootstrap seeding service.

Populates departments, demo users, cameras, and clearly-marked synthetic demo
identities/events only when APP_ENV is development/testing and collections are empty.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Dict, List

import numpy as np

from backend.config import get_settings
from backend.models.domain import (
    AlertStatus,
    AlertType,
    CameraStatus,
    CameraType,
    DepartmentStatus,
    MatchStatus,
    PersonRole,
    PersonStatus,
    UserRole,
)
from backend.repositories.alert_repository import AlertRepository
from backend.repositories.camera_repository import CameraRepository
from backend.repositories.department_repository import DepartmentRepository
from backend.repositories.detection_repository import DetectionRepository
from backend.repositories.person_repository import PersonRepository
from backend.repositories.system_repositories import (
    NotificationRepository,
    SettingsRepository,
    UserRepository,
)
from backend.utils.logger import get_app_logger
from backend.utils.security import hash_password

logger = get_app_logger("smart_campus.seed")


def _synthetic_unit_vector(seed_int: int, dim: int = 128) -> List[float]:
    """Deterministic unit vector for demo records (not real biometric data)."""
    rng = np.random.default_rng(seed_int)
    vec = rng.normal(0.0, 1.0, size=(dim,)).astype(np.float32)
    vec /= float(np.linalg.norm(vec))
    return [float(x) for x in vec.tolist()]


def ensure_seed_data(force_demo: bool = False) -> None:
    """Seed baseline departments, settings, and (in development) demo data."""
    settings = get_settings()
    dept_repo = DepartmentRepository()
    user_repo = UserRepository()
    camera_repo = CameraRepository()
    person_repo = PersonRepository()
    detection_repo = DetectionRepository()
    alert_repo = AlertRepository()
    notification_repo = NotificationRepository()
    settings_repo = SettingsRepository()

    # 1. Default System Settings
    if not settings_repo.get_by_id("default"):
        settings_repo.create(
            {
                "face_match_threshold": settings.face_match_threshold,
                "face_review_threshold": settings.face_review_threshold,
                "frame_skip": settings.frame_skip,
                "recognition_interval": settings.recognition_interval,
                "min_face_size": settings.min_face_size,
                "save_unrecognized_snapshots": settings.save_unrecognized_snapshots,
                "updated_by": "system",
            },
            doc_id="default",
        )

    # 2. Configurable Departments (seeded if empty)
    existing_depts = dept_repo.list_all(order_by=None)
    dept_by_code: Dict[str, Dict] = {d["code"]: d for d in existing_depts}
    if not existing_depts:
        default_depts = [
            ("dept-cse", "Computer Science & Engineering", "CSE"),
            ("dept-ece", "Electronics & Communication Engineering", "ECE"),
            ("dept-eee", "Electrical & Electronics Engineering", "EEE"),
            ("dept-mech", "Mechanical Engineering", "MECH"),
            ("dept-civil", "Civil Engineering", "CIVIL"),
            ("dept-other", "General & Administration", "OTHER"),
        ]
        for dept_id, name, code in default_depts:
            created = dept_repo.create(
                {
                    "name": name,
                    "code": code,
                    "status": DepartmentStatus.ACTIVE.value,
                },
                doc_id=dept_id,
            )
            dept_by_code[code] = created

    if not (settings.is_development or force_demo):
        return

    # 3. Development Demo Users (only if no users exist)
    if not user_repo.list_all(order_by=None):
        demo_users = [
            {
                "id": "user-super-admin",
                "email": "admin@campus.edu",
                "name": "Campus Super Admin",
                "role": UserRole.SUPER_ADMIN.value,
                "department_id": None,
                "password_hash": hash_password("Admin@123"),
                "status": "ACTIVE",
            },
            {
                "id": "user-cse-admin",
                "email": "cse.admin@campus.edu",
                "name": "Dr. Ananya Rao (CSE HOD)",
                "role": UserRole.DEPARTMENT_ADMIN.value,
                "department_id": dept_by_code.get("CSE", {}).get("id", "dept-cse"),
                "password_hash": hash_password("Dept@123"),
                "status": "ACTIVE",
            },
            {
                "id": "user-ece-admin",
                "email": "ece.admin@campus.edu",
                "name": "Prof. Karthik Nair (ECE HOD)",
                "role": UserRole.DEPARTMENT_ADMIN.value,
                "department_id": dept_by_code.get("ECE", {}).get("id", "dept-ece"),
                "password_hash": hash_password("Dept@123"),
                "status": "ACTIVE",
            },
            {
                "id": "user-security",
                "email": "security@campus.edu",
                "name": "Chief Security Officer",
                "role": UserRole.SECURITY_OFFICER.value,
                "department_id": None,
                "password_hash": hash_password("Security@123"),
                "status": "ACTIVE",
            },
        ]
        for user in demo_users:
            uid = user.pop("id")
            user_repo.create(user, doc_id=uid)

    # 4. Demo Cameras
    if not camera_repo.list_all(order_by=None):
        demo_cameras = [
            {
                "id": "cam-main-gate",
                "name": "Main Gate Webcam",
                "location": "Campus Main Entrance",
                "type": CameraType.BROWSER_WEBCAM.value,
                "stream_url": None,
                "department_id": None,
                "status": CameraStatus.ONLINE.value,
            },
            {
                "id": "cam-cse-lobby",
                "name": "CSE Block Lobby",
                "location": "Academic Block A - Floor 1",
                "type": CameraType.BROWSER_WEBCAM.value,
                "stream_url": None,
                "department_id": dept_by_code.get("CSE", {}).get("id", "dept-cse"),
                "status": CameraStatus.ONLINE.value,
            },
            {
                "id": "cam-ece-wing",
                "name": "ECE Wing Entrance",
                "location": "Academic Block B - Floor 2",
                "type": CameraType.RTSP.value,
                "stream_url": "rtsp://camera-placeholder.campus.local/ece-wing",
                "department_id": dept_by_code.get("ECE", {}).get("id", "dept-ece"),
                "status": CameraStatus.MAINTENANCE.value,
            },
        ]
        for cam in demo_cameras:
            cid = cam.pop("id")
            camera_repo.create(cam, doc_id=cid)

    logger.info("Seed check completed (APP_ENV=%s, real-data-only mode)", settings.app_env)
