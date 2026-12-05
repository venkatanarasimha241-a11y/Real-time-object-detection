"""Person repository managing enrolled students/faculty and biometric embeddings."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from backend.repositories.base import BaseRepository


class PersonRepository(BaseRepository):
    collection_name = "persons"

    def get_by_college_id(self, college_id: str) -> Optional[Dict[str, Any]]:
        items = self.list_all(filters={"college_id": college_id.strip().upper()}, order_by=None)
        return items[0] if items else None

    def list_active_with_embeddings(self) -> List[Dict[str, Any]]:
        """Internal-only query used by the matching service; never exposed to UI."""
        active_persons = self.list_all(filters={"status": "ACTIVE"}, order_by=None)
        return [p for p in active_persons if p.get("embedding")]
