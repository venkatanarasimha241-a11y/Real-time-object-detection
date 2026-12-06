"""Dashboard analytics, recent events, system settings, and audit log endpoints."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, Query

from backend.config import get_settings
from backend.dependencies import (
    assert_department_access,
    get_current_user,
    require_roles,
)
from backend.models.domain import (
    AlertStatus,
    CameraStatus,
    MatchStatus,
    PersonRole,
    UserRole,
)
from backend.repositories.alert_repository import AlertRepository
from backend.repositories.camera_repository import CameraRepository
from backend.repositories.department_repository import DepartmentRepository
from backend.repositories.detection_repository import DetectionRepository
from backend.repositories.person_repository import PersonRepository
from backend.repositories.system_repositories import SettingsRepository
from backend.schemas.common import (
    CameraStatItem,
    DashboardStatistics,
    DashboardSummary,
    DepartmentStatItem,
    HourlyTrendItem,
    RecentEventItem,
    SystemSettingsPublic,
    SystemSettingsUpdate,
)
from backend.services.firebase_service import get_firebase_service
from backend.utils.logger import emit_audit_event

router = APIRouter(tags=["Dashboard & Settings"])


def _is_today(iso_ts: str) -> bool:
    if not iso_ts:
        return False
    today_prefix = datetime.now(timezone.utc).date().isoformat()
    return str(iso_ts).startswith(today_prefix)


def _matches_advanced_filters(
    record: Dict,
    ts_field: str,
    camera_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    search: Optional[str] = None,
) -> bool:
    if camera_id and record.get("camera_id") != camera_id:
        return False
    if status_filter and record.get("status") != status_filter:
        return False
    ts_date = str(record.get(ts_field, ""))[:10]
    if date_from and ts_date and ts_date < date_from:
        return False
    if date_to and ts_date and ts_date > date_to:
        return False
    if search:
        needle = search.strip().lower()
        haystack = " ".join(
            [
                str(record.get("person_name", "")),
                str(record.get("camera_name", "")),
                str(record.get("department_code", "")),
                str(record.get("person_role", "")),
            ]
        ).lower()
        if needle not in haystack:
            return False
    return True


@router.get("/api/dashboard/summary", response_model=DashboardSummary)
async def dashboard_summary(
    department_id: Optional[str] = Query(default=None),
    camera_id: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: Dict = Depends(get_current_user),
) -> DashboardSummary:
    """Aggregate exact KPI counts for Admin, Department, and Security dashboards."""
    scoped_dept = assert_department_access(current_user, department_id)

    persons = PersonRepository().list_all(
        filters={"department_id": scoped_dept} if scoped_dept else None,
        order_by=None,
    )
    departments = DepartmentRepository().list_all(order_by=None)
    cameras = CameraRepository().list_all(order_by=None)
    detections = DetectionRepository().list_all(
        filters={"department_id": scoped_dept} if scoped_dept else None,
        order_by=None,
    )
    alerts = AlertRepository().list_all(
        filters={"department_id": scoped_dept} if scoped_dept else None,
        order_by=None,
    )

    if scoped_dept:
        cameras = [c for c in cameras if c.get("department_id") in {None, scoped_dept}]

    filtered_detections = [
        d
        for d in detections
        if _matches_advanced_filters(
            d,
            ts_field="timestamp",
            camera_id=camera_id,
            status_filter=status_filter,
            date_from=date_from,
            date_to=date_to,
            search=search,
        )
    ]
    filtered_alerts = [
        a
        for a in alerts
        if _matches_advanced_filters(
            a,
            ts_field="timestamp",
            camera_id=camera_id,
            date_from=date_from,
            date_to=date_to,
        )
    ]

    students_count = sum(1 for p in persons if p.get("role") == PersonRole.STUDENT.value)
    faculty_count = sum(1 for p in persons if p.get("role") == PersonRole.FACULTY.value)
    active_cameras = sum(1 for c in cameras if c.get("status") == CameraStatus.ONLINE.value)

    # Strictly use today's detections unless user explicitly supplied a custom date range
    det_pool = (
        filtered_detections
        if (date_from or date_to)
        else [d for d in filtered_detections if _is_today(str(d.get("timestamp", "")))]
    )
    recognized_today = sum(
        1 for d in det_pool if d.get("status") == MatchStatus.MATCHED.value
    )
    unrecognized_today = sum(
        1
        for d in det_pool
        if d.get("status") in {MatchStatus.UNRECOGNIZED.value, MatchStatus.REVIEW_REQUIRED.value}
    )
    pending_alerts = sum(
        1 for a in filtered_alerts if a.get("status") == AlertStatus.PENDING.value
    )

    dept_info = (
        DepartmentRepository().get_by_id(scoped_dept) if scoped_dept else None
    )

    return DashboardSummary(
        students_count=students_count,
        faculty_count=faculty_count,
        departments_count=1 if scoped_dept else len(departments),
        active_cameras_count=active_cameras,
        todays_detections_count=len(det_pool),
        recognized_today_count=recognized_today,
        unrecognized_today_count=unrecognized_today,
        pending_alerts_count=pending_alerts,
        department_id=scoped_dept,
        department_name=dept_info.get("name") if dept_info else None,
        department_code=dept_info.get("code") if dept_info else None,
    )


@router.get("/api/dashboard/recent-events", response_model=List[RecentEventItem])
async def recent_events(
    department_id: Optional[str] = Query(default=None),
    camera_id: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=15, ge=1, le=100),
    current_user: Dict = Depends(get_current_user),
) -> List[RecentEventItem]:
    """Return latest recognition and unrecognized events formatted for dashboard tables."""
    scoped_dept = assert_department_access(current_user, department_id)
    all_detections = DetectionRepository().list_all(
        filters={"department_id": scoped_dept} if scoped_dept else None,
        order_by="timestamp",
        descending=True,
    )
    detections = [
        d
        for d in all_detections
        if _matches_advanced_filters(
            d,
            ts_field="timestamp",
            camera_id=camera_id,
            status_filter=status_filter,
            date_from=date_from,
            date_to=date_to,
            search=search,
        )
    ][:limit]

    results: List[RecentEventItem] = []
    for d in detections:
        results.append(
            RecentEventItem(
                id=str(d["id"]),
                name=str(d.get("person_name", "Unrecognized")),
                role=str(d.get("person_role") or "Visitor / Alert"),
                department=str(d.get("department_code") or "Campus-Wide"),
                department_id=d.get("department_id"),
                camera=str(d.get("camera_name", "Camera")),
                camera_id=str(d.get("camera_id", "")),
                time=str(d.get("timestamp", "")),
                confidence=float(d.get("confidence", 0.0)),
                status=str(d.get("status", MatchStatus.UNRECOGNIZED.value)),
            )
        )
    return results


@router.get("/api/dashboard/statistics", response_model=DashboardStatistics)
async def dashboard_statistics(
    department_id: Optional[str] = Query(default=None),
    camera_id: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: Dict = Depends(get_current_user),
) -> DashboardStatistics:
    """Return department-wise counts, hourly activity series, and status breakdown for charts."""
    scoped_dept = assert_department_access(current_user, department_id)
    departments = DepartmentRepository().list_all(order_by="code", descending=False)
    if scoped_dept:
        departments = [d for d in departments if d["id"] == scoped_dept]

    raw_detections = DetectionRepository().list_all(
        filters={"department_id": scoped_dept} if scoped_dept else None,
        order_by="timestamp",
        descending=False,
    )
    detections = [
        d
        for d in raw_detections
        if _matches_advanced_filters(
            d,
            ts_field="timestamp",
            camera_id=camera_id,
            status_filter=status_filter,
            date_from=date_from,
            date_to=date_to,
            search=search,
        )
    ]

    by_dept_acc: Dict[str, Dict[str, int]] = {
        d["id"]: {"students": 0, "faculty": 0, "unrecognized": 0, "total": 0}
        for d in departments
    }
    hourly_acc: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {"recognized": 0, "unrecognized": 0, "review_required": 0}
    )
    camera_acc: Dict[str, Dict[str, object]] = {}
    role_acc: Dict[str, int] = {
        PersonRole.STUDENT.value: 0,
        PersonRole.FACULTY.value: 0,
        "Unrecognized / Visitor": 0,
    }
    status_breakdown: Dict[str, int] = {
        MatchStatus.MATCHED.value: 0,
        MatchStatus.UNRECOGNIZED.value: 0,
        MatchStatus.REVIEW_REQUIRED.value: 0,
    }

    for det in detections:
        st = str(det.get("status", MatchStatus.UNRECOGNIZED.value))
        status_breakdown[st] = status_breakdown.get(st, 0) + 1

        if st == MatchStatus.MATCHED.value:
            prole = str(det.get("person_role") or PersonRole.STUDENT.value)
            role_acc[prole] = role_acc.get(prole, 0) + 1
        else:
            role_acc["Unrecognized / Visitor"] += 1

        cam_id = str(det.get("camera_id", "unknown"))
        cam_name = str(det.get("camera_name", "Camera"))
        if cam_id not in camera_acc:
            camera_acc[cam_id] = {"name": cam_name, "recognized": 0, "unrecognized": 0, "total": 0}
        camera_acc[cam_id]["total"] = int(camera_acc[cam_id]["total"]) + 1
        if st == MatchStatus.MATCHED.value:
            camera_acc[cam_id]["recognized"] = int(camera_acc[cam_id]["recognized"]) + 1
        else:
            camera_acc[cam_id]["unrecognized"] = int(camera_acc[cam_id]["unrecognized"]) + 1

        did = det.get("department_id")
        if did and did in by_dept_acc:
            by_dept_acc[did]["total"] += 1
            if st == MatchStatus.MATCHED.value:
                if det.get("person_role") == PersonRole.FACULTY.value:
                    by_dept_acc[did]["faculty"] += 1
                else:
                    by_dept_acc[did]["students"] += 1
            else:
                by_dept_acc[did]["unrecognized"] += 1

        ts = str(det.get("timestamp", ""))
        hour_label = ts[11:13] + ":00" if len(ts) >= 13 else "00:00"
        if st == MatchStatus.MATCHED.value:
            hourly_acc[hour_label]["recognized"] += 1
        elif st == MatchStatus.REVIEW_REQUIRED.value:
            hourly_acc[hour_label]["review_required"] += 1
        else:
            hourly_acc[hour_label]["unrecognized"] += 1

    dept_stats = [
        DepartmentStatItem(
            department_id=d["id"],
            department_code=d["code"],
            department_name=d["name"],
            students_recognized=by_dept_acc[d["id"]]["students"],
            faculty_recognized=by_dept_acc[d["id"]]["faculty"],
            unrecognized_events=by_dept_acc[d["id"]]["unrecognized"],
            total_events=by_dept_acc[d["id"]]["total"],
        )
        for d in departments
    ]

    hourly_items = [
        HourlyTrendItem(
            hour=hr,
            recognized=vals["recognized"],
            unrecognized=vals["unrecognized"],
            review_required=vals["review_required"],
        )
        for hr, vals in sorted(hourly_acc.items())
    ]

    camera_items = [
        CameraStatItem(
            camera_id=cid,
            camera_name=str(vals["name"]),
            recognized=int(vals["recognized"]),
            unrecognized=int(vals["unrecognized"]),
            total=int(vals["total"]),
        )
        for cid, vals in camera_acc.items()
    ]

    return DashboardStatistics(
        by_department=dept_stats,
        hourly_trend=hourly_items,
        by_camera=camera_items,
        by_role=role_acc,
        status_breakdown=status_breakdown,
    )


@router.get("/api/settings", response_model=SystemSettingsPublic)
async def get_system_settings(
    current_user: Dict = Depends(get_current_user),
) -> SystemSettingsPublic:
    """Return active AI thresholds, frame-skip settings, and storage backend status."""
    _ = current_user
    cfg = get_settings()
    saved = SettingsRepository().get_by_id("default") or {}
    fb_mode = get_firebase_service().mode
    return SystemSettingsPublic(
        face_match_threshold=float(saved.get("face_match_threshold", cfg.face_match_threshold)),
        face_review_threshold=float(saved.get("face_review_threshold", cfg.face_review_threshold)),
        frame_skip=int(saved.get("frame_skip", cfg.frame_skip)),
        recognition_interval=float(saved.get("recognition_interval", cfg.recognition_interval)),
        min_face_size=int(saved.get("min_face_size", cfg.min_face_size)),
        save_unrecognized_snapshots=bool(
            saved.get("save_unrecognized_snapshots", cfg.save_unrecognized_snapshots)
        ),
        data_backend_mode=fb_mode,
        updated_at=saved.get("updated_at"),
        updated_by=saved.get("updated_by"),
    )


@router.put("/api/settings", response_model=SystemSettingsPublic)
async def update_system_settings(
    payload: SystemSettingsUpdate,
    current_user: Dict = Depends(require_roles(UserRole.SUPER_ADMIN)),
) -> SystemSettingsPublic:
    """Update runtime AI threshold and performance settings (Super Admin only)."""
    repo = SettingsRepository()
    patch = payload.model_dump(exclude_none=True, exclude={"extra"})
    patch["updated_by"] = current_user["email"]
    if repo.get_by_id("default"):
        repo.update("default", patch)
    else:
        repo.create(patch, doc_id="default")

    emit_audit_event(
        actor=str(current_user["id"]),
        action="SETTINGS_UPDATE",
        resource_id="default",
        status="SUCCESS",
        metadata=patch,
    )
    return await get_system_settings(current_user)


@router.get("/api/audit-logs")
async def list_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: Dict = Depends(require_roles(UserRole.SUPER_ADMIN)),
) -> List[Dict]:
    """Return recent structured JSON audit log entries (Super Admin only)."""
    _ = current_user
    import json
    from backend.config import ROOT_DIR

    log_path = ROOT_DIR / "logs" / "audit.log"
    if not log_path.is_file():
        return []
    lines = log_path.read_text(encoding="utf-8").splitlines()
    entries: List[Dict] = []
    for line in reversed(lines[-limit:]):
        try:
            entries.append(json.loads(line))
        except Exception:
            continue
    return entries
