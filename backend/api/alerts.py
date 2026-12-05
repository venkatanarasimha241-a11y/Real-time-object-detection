"""Security alerts and in-dashboard notifications APIs."""

from __future__ import annotations

from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.dependencies import (
    assert_department_access,
    get_current_user,
    require_roles,
)
from backend.models.domain import AlertStatus, UserRole
from backend.repositories.alert_repository import AlertRepository
from backend.repositories.base import utc_now_iso
from backend.schemas.common import (
    AlertListResponse,
    AlertPublic,
    AlertResolveRequest,
    AlertReviewRequest,
    NotificationPublic,
)
from backend.services.notification_service import get_notification_service
from backend.utils.logger import emit_audit_event

router = APIRouter(tags=["Alerts & Notifications"])


@router.get("/api/alerts", response_model=AlertListResponse)
async def list_alerts(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    alert_type: Optional[str] = Query(default=None, alias="type"),
    camera_id: Optional[str] = Query(default=None),
    department_id: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: Dict = Depends(get_current_user),
) -> AlertListResponse:
    """List security alerts with advanced filtering (scoped for Department Admins)."""
    scoped_dept = assert_department_access(current_user, department_id)
    filters: Dict[str, object] = {}
    if status_filter:
        filters["status"] = status_filter
    if alert_type:
        filters["type"] = alert_type
    if camera_id:
        filters["camera_id"] = camera_id
    if scoped_dept:
        filters["department_id"] = scoped_dept

    all_items = AlertRepository().list_all(
        filters=filters or None,
        order_by="timestamp",
        descending=True,
    )
    filtered = []
    needle = search.strip().lower() if search else None
    for item in all_items:
        ts_date = str(item.get("timestamp", ""))[:10]
        if date_from and ts_date and ts_date < date_from:
            continue
        if date_to and ts_date and ts_date > date_to:
            continue
        if needle:
            haystack = " ".join(
                [
                    str(item.get("label", "")),
                    str(item.get("camera_name", "")),
                    str(item.get("notes", "")),
                    str(item.get("reviewed_by", "")),
                ]
            ).lower()
            if needle not in haystack:
                continue
        filtered.append(item)

    total = len(filtered)
    paged = filtered[offset : offset + limit]
    return AlertListResponse(
        items=[AlertPublic(**item) for item in paged],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/api/alerts/{alert_id}", response_model=AlertPublic)
async def get_alert(
    alert_id: str,
    current_user: Dict = Depends(get_current_user),
) -> AlertPublic:
    """Retrieve a single security alert."""
    alert = AlertRepository().get_by_id(alert_id)
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")
    assert_department_access(current_user, alert.get("department_id"))
    return AlertPublic(**alert)


@router.patch("/api/alerts/{alert_id}", response_model=AlertPublic)
async def review_alert(
    alert_id: str,
    payload: AlertReviewRequest,
    current_user: Dict = Depends(
        require_roles(UserRole.SUPER_ADMIN, UserRole.SECURITY_OFFICER)
    ),
) -> AlertPublic:
    """Review or update status/notes on a security alert."""
    updated = AlertRepository().update(
        alert_id,
        {
            "status": payload.status.value,
            "reviewed_by": current_user["email"],
            "reviewed_at": utc_now_iso(),
            "notes": payload.notes,
        },
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")

    emit_audit_event(
        actor=str(current_user["id"]),
        action="ALERT_REVIEW",
        resource_id=alert_id,
        status="SUCCESS",
        metadata={"new_status": payload.status.value},
    )
    return AlertPublic(**updated)


@router.post("/api/alerts/{alert_id}/resolve", response_model=AlertPublic)
async def resolve_alert(
    alert_id: str,
    payload: AlertResolveRequest,
    current_user: Dict = Depends(
        require_roles(UserRole.SUPER_ADMIN, UserRole.SECURITY_OFFICER)
    ),
) -> AlertPublic:
    """Mark a security alert as RESOLVED after verification."""
    updated = AlertRepository().update(
        alert_id,
        {
            "status": AlertStatus.RESOLVED.value,
            "reviewed_by": current_user["email"],
            "reviewed_at": utc_now_iso(),
            "notes": payload.notes or "Verified and resolved by security.",
        },
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")

    emit_audit_event(
        actor=str(current_user["id"]),
        action="ALERT_RESOLVE",
        resource_id=alert_id,
        status="SUCCESS",
    )
    return AlertPublic(**updated)


@router.get("/api/notifications", response_model=List[NotificationPublic])
async def list_notifications(
    limit: int = Query(default=25, ge=1, le=100),
    current_user: Dict = Depends(get_current_user),
) -> List[NotificationPublic]:
    """List recent in-dashboard notifications scoped by user role."""
    dept_id = (
        current_user.get("department_id")
        if current_user.get("role") == UserRole.DEPARTMENT_ADMIN.value
        else None
    )
    items = get_notification_service().list_notifications(department_id=dept_id, limit=limit)
    return [NotificationPublic(**item) for item in items]


@router.patch("/api/notifications/{notification_id}/read", response_model=NotificationPublic)
async def mark_notification_read(
    notification_id: str,
    current_user: Dict = Depends(get_current_user),
) -> NotificationPublic:
    """Mark an in-dashboard notification as READ."""
    _ = current_user
    updated = get_notification_service().mark_read(notification_id)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    return NotificationPublic(**updated)
