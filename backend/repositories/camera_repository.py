"""Camera repository."""

from __future__ import annotations

from backend.repositories.base import BaseRepository


class CameraRepository(BaseRepository):
    collection_name = "cameras"
