"""User, Notification, AuditLog, and SystemSettings repositories."""

from __future__ import annotations

from typing import Any, Dict, Optional

from backend.repositories.base import BaseRepository


class UserRepository(BaseRepository):
    collection_name = "users"

    def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        items = self.list_all(filters={"email": email.strip().lower()}, order_by=None)
        return items[0] if items else None


class NotificationRepository(BaseRepository):
    collection_name = "notifications"


class AuditLogRepository(BaseRepository):
    collection_name = "audit_logs"


class SettingsRepository(BaseRepository):
    collection_name = "system_settings"


class PushSubscriptionRepository(BaseRepository):
    collection_name = "push_subscriptions"
