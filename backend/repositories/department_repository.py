"""Department repository."""

from __future__ import annotations

from typing import Any, Dict, Optional

from backend.repositories.base import BaseRepository


class DepartmentRepository(BaseRepository):
    collection_name = "departments"

    def get_by_code(self, code: str) -> Optional[Dict[str, Any]]:
        items = self.list_all(filters={"code": code.strip().upper()}, order_by=None)
        return items[0] if items else None
