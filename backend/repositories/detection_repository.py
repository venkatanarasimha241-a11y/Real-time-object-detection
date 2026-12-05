"""Detection event repository."""

from __future__ import annotations

from backend.repositories.base import BaseRepository


class DetectionRepository(BaseRepository):
    collection_name = "detections"
