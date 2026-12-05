"""Notification service supporting in-dashboard alerts and extensible channel adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from functools import lru_cache
from typing import Any, Dict, List, Optional

from backend.models.domain import NotificationStatus
from backend.repositories.base import utc_now_iso
from backend.repositories.system_repositories import NotificationRepository
from backend.utils.logger import get_app_logger

logger = get_app_logger("smart_campus.notifications")


class NotificationChannel(ABC):
    """Future-ready interface for Email, Web Push, or Department Webhook delivery."""

    @abstractmethod
    def dispatch(self, payload: Dict[str, Any]) -> None:
        """Deliver notification payload via external channel."""


class InDashboardNotificationChannel(NotificationChannel):
    """Primary persisted dashboard notification channel."""

    def __init__(self, repo: NotificationRepository) -> None:
        self._repo = repo

    def dispatch(self, payload: Dict[str, Any]) -> None:
        self._repo.create(
            {
                "department_id": payload.get("department_id"),
                "alert_id": payload.get("alert_id"),
                "detection_id": payload.get("detection_id"),
                "message": payload["message"],
                "channel": "DASHBOARD",
                "status": NotificationStatus.UNREAD.value,
                "created_at": utc_now_iso(),
            }
        )


class NotificationService:
    """Manages creation, listing, and acknowledgement of campus/department notifications."""

    def __init__(
        self,
        repo: Optional[NotificationRepository] = None,
        extra_channels: Optional[List[NotificationChannel]] = None,
    ) -> None:
        self._repo = repo or NotificationRepository()
        self._channels: List[NotificationChannel] = [
            InDashboardNotificationChannel(self._repo),
            *(extra_channels or []),
        ]

    def notify(
        self,
        message: str,
        department_id: Optional[str] = None,
        alert_id: Optional[str] = None,
        detection_id: Optional[str] = None,
    ) -> None:
        payload = {
            "department_id": department_id,
            "alert_id": alert_id,
            "detection_id": detection_id,
            "message": message,
        }
        for channel in self._channels:
            try:
                channel.dispatch(payload)
            except Exception as exc:
                logger.warning("Notification channel dispatch failed: %s", exc)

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


@lru_cache(maxsize=1)
def get_notification_service() -> NotificationService:
    return NotificationService()
