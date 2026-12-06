"""Department routing and event-creation service.

Strictly decouples department lookup & event routing from camera capture logic.
Departments are always resolved dynamically from the DepartmentRepository.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, Optional

from backend.models.domain import AlertStatus, AlertType, MatchStatus
from backend.repositories.alert_repository import AlertRepository
from backend.repositories.base import utc_now_iso
from backend.repositories.department_repository import DepartmentRepository
from backend.repositories.detection_repository import DetectionRepository
from backend.services.notification_service import (
    NotificationService,
    get_notification_service,
)


class RoutingService:
    """Routes matched detections to departments and unrecognized events to security alerts."""

    def __init__(
        self,
        department_repo: Optional[DepartmentRepository] = None,
        detection_repo: Optional[DetectionRepository] = None,
        alert_repo: Optional[AlertRepository] = None,
        notification_service: Optional[NotificationService] = None,
    ) -> None:
        self._department_repo = department_repo or DepartmentRepository()
        self._detection_repo = detection_repo or DetectionRepository()
        self._alert_repo = alert_repo or AlertRepository()
        self._notification_service = notification_service or get_notification_service()

    def resolve_department(self, department_id: Optional[str]) -> Optional[Dict[str, Any]]:
        if not department_id:
            return None
        return self._department_repo.get_by_id(department_id)

    def route_recognition_outcome(
        self,
        camera: Dict[str, Any],
        match_status: MatchStatus,
        confidence: float,
        person_meta: Optional[Dict[str, Any]] = None,
        snapshot_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Persist a detection event and, when appropriate, a security alert & notification."""
        timestamp = utc_now_iso()
        camera_id = str(camera["id"])
        camera_name = str(camera.get("name", "Campus Camera"))

        department: Optional[Dict[str, Any]] = None
        if person_meta and person_meta.get("department_id"):
            department = self.resolve_department(person_meta["department_id"])
        elif camera.get("department_id"):
            department = self.resolve_department(camera["department_id"])

        dept_id = department["id"] if department else None
        dept_code = department.get("code") if department else None
        dept_name = department.get("name") if department else None

        if match_status == MatchStatus.MATCHED and person_meta:
            person_name = str(person_meta.get("name", "Verified Person"))
            person_role = str(person_meta.get("role", "Student"))
            person_id = str(person_meta["id"])
            label = f"{person_name} ({dept_code or 'Campus'})"
        elif match_status == MatchStatus.REVIEW_REQUIRED:
            person_name = "Pending Verification"
            person_role = None
            person_id = person_meta["id"] if person_meta else None
            label = "Pending Verification"
        else:
            person_name = "Unrecognized"
            person_role = None
            person_id = None
            label = "Unrecognized / Not Verified"

        detection = self._detection_repo.create(
            {
                "person_id": person_id,
                "person_name": person_name,
                "person_role": person_role,
                "camera_id": camera_id,
                "camera_name": camera_name,
                "department_id": dept_id,
                "department_code": dept_code,
                "department_name": dept_name,
                "timestamp": timestamp,
                "confidence": round(float(confidence), 4),
                "status": match_status.value,
                "snapshot_url": snapshot_url,
            }
        )

        alert_record: Optional[Dict[str, Any]] = None
        if match_status in {MatchStatus.UNRECOGNIZED, MatchStatus.REVIEW_REQUIRED}:
            alert_type = (
                AlertType.REVIEW_REQUIRED
                if match_status == MatchStatus.REVIEW_REQUIRED
                else AlertType.UNRECOGNIZED_PERSON
            )
            alert_label = (
                "Pending Verification"
                if match_status == MatchStatus.REVIEW_REQUIRED
                else "Unrecognized / Not Verified"
            )
            alert_record = self._alert_repo.create(
                {
                    "camera_id": camera_id,
                    "camera_name": camera_name,
                    "detection_id": detection["id"],
                    "department_id": dept_id,
                    "timestamp": timestamp,
                    "type": alert_type.value,
                    "label": alert_label,
                    "confidence": round(float(confidence), 4),
                    "snapshot_url": snapshot_url,
                    "status": AlertStatus.PENDING.value,
                    "reviewed_by": None,
                    "reviewed_at": None,
                    "notes": None,
                }
            )
            msg_prefix = (
                "Pending verification face detected"
                if match_status == MatchStatus.REVIEW_REQUIRED
                else "New unrecognized person detected"
            )
            # Targeted strictly to Security Officers (and Super Admin), NOT unrelated departments
            self._notification_service.notify(
                message=f"{msg_prefix} at {camera_name}.",
                department_id=dept_id,
                target_role="SECURITY_OFFICER",
                category="SECURITY",
                severity="WARNING",
                alert_id=alert_record["id"],
                detection_id=detection["id"],
            )
        else:
            # Targeted strictly to the detected person's user account (if any) and their Department Admin
            target_uids = self._notification_service.resolve_user_ids_for_person(
                person_meta=person_meta,
                department_id=dept_id,
            )
            if target_uids:
                for uid in target_uids:
                    self._notification_service.notify(
                        message=f"{person_name} ({person_role}) verified at {camera_name}.",
                        department_id=dept_id,
                        target_user_id=uid,
                        target_person_id=person_id,
                        category="IDENTITY",
                        severity="INFO",
                        detection_id=detection["id"],
                    )
            else:
                self._notification_service.notify(
                    message=f"{person_name} ({person_role}) verified at {camera_name}.",
                    department_id=dept_id,
                    target_person_id=person_id,
                    category="IDENTITY",
                    severity="INFO",
                    detection_id=detection["id"],
                )

        return {
            "detection": detection,
            "alert": alert_record,
            "department": department,
            "label": label,
        }

    def route_danger_zone_alert(
        self,
        camera: Dict[str, Any],
        hazard_type: str,
        severity: str,
        confidence: float,
        person_meta: Optional[Dict[str, Any]] = None,
        snapshot_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a Danger Zone alert and notify ONLY the affected person/dept & security."""
        timestamp = utc_now_iso()
        camera_id = str(camera["id"])
        camera_name = str(camera.get("name", "Campus Camera"))
        dept_id = (
            person_meta.get("department_id")
            if person_meta and person_meta.get("department_id")
            else camera.get("department_id")
        )
        person_id = str(person_meta["id"]) if person_meta else None
        person_name = str(person_meta["name"]) if person_meta else "Unrecognized Person"

        alert_record = self._alert_repo.create(
            {
                "camera_id": camera_id,
                "camera_name": camera_name,
                "detection_id": None,
                "department_id": dept_id,
                "timestamp": timestamp,
                "type": AlertType.DANGER_ZONE.value,
                "label": f"Danger Zone ({hazard_type}) near {person_name}",
                "hazard_type": hazard_type,
                "affected_person_id": person_id,
                "affected_person_name": person_name,
                "confidence": round(float(confidence), 4),
                "snapshot_url": snapshot_url,
                "status": AlertStatus.PENDING.value,
                "reviewed_by": None,
                "reviewed_at": None,
                "notes": f"Severity: {severity}. Immediate safety check recommended.",
            }
        )

        # Notify specific user(s) associated with the person & their department admin
        target_uids = self._notification_service.resolve_user_ids_for_person(
            person_meta=person_meta,
            department_id=dept_id,
        )
        msg = f"DANGER ZONE ALERT ({hazard_type}): {person_name} detected near hazard at {camera_name}!"
        for uid in target_uids:
            self._notification_service.notify(
                message=msg,
                department_id=dept_id,
                target_user_id=uid,
                target_person_id=person_id,
                category="DANGER_ZONE",
                severity=severity,
                alert_id=alert_record["id"],
            )

        # Also notify Security Officers on duty
        self._notification_service.notify(
            message=msg,
            department_id=dept_id,
            target_role="SECURITY_OFFICER",
            target_person_id=person_id,
            category="DANGER_ZONE",
            severity=severity,
            alert_id=alert_record["id"],
        )

        return alert_record


@lru_cache(maxsize=1)
def get_routing_service() -> RoutingService:
    return RoutingService()
