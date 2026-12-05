"""Security alert repository."""

from __future__ import annotations

from backend.repositories.base import BaseRepository


class AlertRepository(BaseRepository):
    collection_name = "alerts"
