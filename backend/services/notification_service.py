"""Targeted notification & Web Push service.

Routes notifications strictly to the specific person/user, department admin, or
security officer responsible — never broadcasting private identity/hazard alerts to everyone.
"""

from __future__ import annotations

import asyncio
import threading
from abc import ABC, abstractmethod
from functools import lru_cache
from typing import Any, Dict, List, Optional, Set

from backend.config import get_settings
from backend.models.domain import NotificationStatus, UserRole
from backend.repositories.base import utc_now_iso
from backend.repositories.system_repositories import (
    NotificationRepository,
    PushSubscriptionRepository,
    UserRepository,
)
from backend.utils.logger import get_app_logger

logger = get_app_logger("smart_campus.notifications")


class NotificationChannel(ABC):
    """Extensible interface for Web Push, Email, or Webhook delivery."""

    @abstractmethod
    def dispatch(self, payload: Dict[str, Any]) -> None:
        """Deliver notification payload via external channel."""


class InDashboardNotificationChannel(NotificationChannel):
    """Persists targeted notifications to Firestore / in-memory store."""

    def __init__(self, repo: NotificationRepository) -> None:
        self._repo = repo

    def dispatch(self, payload: Dict[str, Any]) -> None:
        record = self._repo.create(
            {
                "department_id": payload.get("department_id"),
                "target_user_id": payload.get("target_user_id"),
                "target_person_id": payload.get("target_person_id"),
                "target_role": payload.get("target_role"),
                "category": payload.get("category", "IDENTITY"),
                "severity": payload.get("severity", "INFO"),
                "alert_id": payload.get("alert_id"),
                "detection_id": payload.get("detection_id"),
                "message": payload["message"],
                "channel": "WEB_PUSH_AND_DASHBOARD",
                "status": NotificationStatus.UNREAD.value,
                "created_at": utc_now_iso(),
            }
        )
        payload["saved_record"] = record


class NotificationService:
    """Manages targeted notifications, browser Web Push subscriptions, and SSE streams."""

    def __init__(
        self,
        repo: Optional[NotificationRepository] = None,
        push_repo: Optional[PushSubscriptionRepository] = None,
        extra_channels: Optional[List[NotificationChannel]] = None,
    ) -> None:
        self._repo = repo or NotificationRepository()
        self._push_repo = push_repo or PushSubscriptionRepository()
        self._channels: List[NotificationChannel] = [
            InDashboardNotificationChannel(self._repo),
            *(extra_channels or []),
        ]
        self._sse_lock = threading.Lock()
        self._subscribers: Dict[str, Set[tuple[asyncio.AbstractEventLoop, asyncio.Queue]]] = {}

    def _is_visible_to_user(self, notif: Dict[str, Any], user: Dict[str, Any]) -> bool:
        """Strict per-user & per-role/department targeting check."""
        uid = str(user.get("id", ""))
        role = str(user.get("role", ""))
        user_dept = user.get("department_id")

        target_uid = notif.get("target_user_id")
        target_role = notif.get("target_role")
        target_dept = notif.get("department_id")

        # 1. Explicitly targeted to a specific user ID
        if target_uid:
            return str(target_uid) == uid

        # 2. Explicitly targeted to a role (e.g. SECURITY_OFFICER)
        if target_role:
            if role == str(target_role):
                return True
            if role == UserRole.SUPER_ADMIN.value and str(target_role) == UserRole.SECURITY_OFFICER.value:
                return True
            return False

        # 3. Explicitly targeted to a department (only that department's admin or super admin)
        if target_dept:
            if role == UserRole.DEPARTMENT_ADMIN.value:
                return str(user_dept) == str(target_dept)
            return role == UserRole.SUPER_ADMIN.value

        # Fallback: Super Admin only
        return role == UserRole.SUPER_ADMIN.value

    def notify(
        self,
        message: str,
        department_id: Optional[str] = None,
        target_user_id: Optional[str] = None,
        target_person_id: Optional[str] = None,
        target_role: Optional[str] = None,
        category: str = "IDENTITY",
        severity: str = "INFO",
        alert_id: Optional[str] = None,
        detection_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        payload: Dict[str, Any] = {
            "department_id": department_id,
            "target_user_id": target_user_id,
            "target_person_id": target_person_id,
            "target_role": target_role,
            "category": category,
            "severity": severity,
            "alert_id": alert_id,
            "detection_id": detection_id,
            "message": message,
        }
        for channel in self._channels:
            try:
                channel.dispatch(payload)
            except Exception as exc:
                logger.warning("Notification channel dispatch failed: %s", exc)

        saved = payload.get("saved_record")
        if saved:
            self._broadcast_to_matching_sse(saved)
        return saved

    def resolve_user_ids_for_person(
        self,
        person_meta: Optional[Dict[str, Any]],
        department_id: Optional[str],
    ) -> List[str]:
        """Find exact operator/user IDs associated with the detected person or their department."""
        users = UserRepository().list_all(order_by=None)
        matched_ids: List[str] = []
        person_email = (
            str(person_meta.get("email") or "").strip().lower()
            if person_meta
            else ""
        )
        for u in users:
            if person_email and str(u.get("email", "")).strip().lower() == person_email:
                matched_ids.append(str(u["id"]))
            elif (
                department_id
                and u.get("role") == UserRole.DEPARTMENT_ADMIN.value
                and u.get("department_id") == department_id
            ):
                matched_ids.append(str(u["id"]))
        return list(dict.fromkeys(matched_ids))

    def list_notifications_for_user(
        self,
        user: Dict[str, Any],
        limit: int = 25,
    ) -> List[Dict[str, Any]]:
        """Return only notifications specifically targeted to this user."""
        all_items = self._repo.list_all(order_by="created_at", descending=True)
        scoped = [item for item in all_items if self._is_visible_to_user(item, user)]
        return scoped[:limit]

    def list_notifications(
        self,
        department_id: Optional[str] = None,
        limit: int = 25,
    ) -> List[Dict[str, Any]]:
        filters = {"department_id": department_id} if department_id else None
        items, _ = self._repo.list_paginated(
            filters=filters,
            order_by="created_at",
            descending=True,
            limit=limit,
            offset=0,
        )
        return items

    def mark_read(self, notification_id: str) -> Optional[Dict[str, Any]]:
        return self._repo.update(notification_id, {"status": NotificationStatus.READ.value})

    def save_push_subscription(
        self,
        user_id: str,
        endpoint: str,
        keys: Optional[Dict[str, str]] = None,
        fcm_token: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Store browser Web Push / FCM subscription for targeted user delivery."""
        return self._push_repo.create(
            {
                "user_id": user_id,
                "endpoint": endpoint,
                "keys": keys or {},
                "fcm_token": fcm_token,
            },
            doc_id=f"sub-{user_id}",
        )

    def get_vapid_public_config(self) -> Dict[str, Any]:
        cfg = get_settings()
        pub = cfg.firebase_vapid_public_key.strip()
        return {
            "vapid_public_key": pub,
            "web_push_enabled": bool(pub and "your-vapid" not in pub),
        }

    def register_sse_client(
        self, user: Dict[str, Any]
    ) -> tuple[asyncio.AbstractEventLoop, asyncio.Queue]:
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue = asyncio.Queue(maxsize=50)
        entry = (loop, queue)
        uid = str(user["id"])
        with self._sse_lock:
            self._subscribers.setdefault(uid, set()).add(entry)
        return entry

    def unregister_sse_client(
        self, user_id: str, entry: tuple[asyncio.AbstractEventLoop, asyncio.Queue]
    ) -> None:
        with self._sse_lock:
            entries = self._subscribers.get(user_id)
            if entries and entry in entries:
                entries.remove(entry)

    def _broadcast_to_matching_sse(self, notif: Dict[str, Any]) -> None:
        users_by_id = {str(u["id"]): u for u in UserRepository().list_all(order_by=None)}
        with self._sse_lock:
            for uid, entries in self._subscribers.items():
                user = users_by_id.get(uid)
                if not user or not self._is_visible_to_user(notif, user):
                    continue
                for loop, q in list(entries):
                    try:
                        loop.call_soon_threadsafe(q.put_nowait, notif)
                    except Exception:
                        pass


@lru_cache(maxsize=1)
def get_notification_service() -> NotificationService:
    return NotificationService()
