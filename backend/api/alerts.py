"""Security alerts and in-dashboard notifications APIs."""

from __future__ import annotations

import asyncio
import json
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse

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
    PushConfigResponse,
    PushSubscriptionRequest,
)
from backend.services.notification_service import get_notification_service
from backend.utils.logger import emit_audit_event
from backend.utils.security import decode_access_token
from backend.repositories.system_repositories import UserRepository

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
    """List recent targeted notifications visible ONLY to this authenticated user."""
    items = get_notification_service().list_notifications_for_user(
        user=current_user, limit=limit
    )
    return [NotificationPublic(**item) for item in items]


@router.get("/api/notifications/push-config", response_model=PushConfigResponse)
async def get_push_config(
    current_user: Dict = Depends(get_current_user),
) -> PushConfigResponse:
    """Return public VAPID key pair for browser Web Push registration (never exposes private key)."""
    _ = current_user
    return PushConfigResponse(**get_notification_service().get_vapid_public_config())


@router.post("/api/notifications/subscribe", status_code=status.HTTP_201_CREATED)
async def subscribe_web_push(
    payload: PushSubscriptionRequest,
    current_user: Dict = Depends(get_current_user),
) -> Dict[str, str]:
    """Register browser Web Push / FCM subscription for targeted user notifications."""
    get_notification_service().save_push_subscription(
        user_id=str(current_user["id"]),
        endpoint=payload.endpoint,
        keys=payload.keys,
        fcm_token=payload.fcm_token,
    )
    return {"status": "subscribed", "user_id": str(current_user["id"])}


@router.get("/api/notifications/stream")
async def stream_notifications(token: str = Query(..., min_length=10)) -> StreamingResponse:
    """Real-time Server-Sent Events (SSE) stream delivering targeted notifications per user."""
    try:
        decoded = decode_access_token(token)
        uid = str(decoded.get("sub", ""))
        user = UserRepository().get_by_id(uid)
        if not user or user.get("status") != "ACTIVE":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session.")
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token.") from exc

    svc = get_notification_service()
    entry = svc.register_sse_client(user)
    _, queue = entry

    async def event_generator():
        try:
            yield f"data: {json.dumps({'type': 'connected', 'user_id': user['id']})}\n\n"
            while True:
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=20.0)
                    yield f"data: {json.dumps({'type': 'notification', 'notification': item})}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            svc.unregister_sse_client(str(user["id"]), entry)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/api/notifications/test", response_model=NotificationPublic)
async def send_test_notification(
    current_user: Dict = Depends(get_current_user),
) -> NotificationPublic:
    """Send a targeted test Web & Browser Notification to the current user only."""
    saved = get_notification_service().notify(
        message=f"Test notification delivered specifically to {current_user['name']} ({current_user['role']}).",
        target_user_id=str(current_user["id"]),
        category="IDENTITY",
        severity="INFO",
    )
    if not saved:
        raise HTTPException(status_code=500, detail="Failed to create test notification.")
    return NotificationPublic(**saved)


@router.post("/api/notifications/read-all")
async def mark_all_notifications_read(
    current_user: Dict = Depends(get_current_user),
) -> Dict[str, int]:
    """Mark all visible targeted notifications for the current user as READ."""
    svc = get_notification_service()
    items = svc.list_notifications_for_user(current_user, limit=100)
    updated = 0
    for item in items:
        if item.get("status") != "READ":
            svc.mark_read(str(item["id"]))
            updated += 1
    return {"marked_read": updated}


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
