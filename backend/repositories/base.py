"""Base repository providing a unified interface over Firestore and in-memory store."""

from __future__ import annotations

import copy
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from google.cloud.firestore_v1.base_query import FieldFilter

from backend.services.firebase_service import FirebaseService, get_firebase_service
from backend.utils.logger import get_app_logger

logger = get_app_logger("smart_campus.repository")

# Global thread-safe in-memory store keyed by collection name -> doc_id -> doc dict.
_MEMORY_STORE: Dict[str, Dict[str, Dict[str, Any]]] = {}
_MEMORY_LOCK = threading.RLock()


def reset_memory_store() -> None:
    """Clear all in-memory collections (primarily for deterministic testing)."""
    with _MEMORY_LOCK:
        _MEMORY_STORE.clear()


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


class BaseRepository:
    """Generic CRUD + query repository backed by Firestore or in-memory store."""

    collection_name: str = ""

    def __init__(self, firebase_service: Optional[FirebaseService] = None) -> None:
        if not self.collection_name:
            raise ValueError("Repository subclass must define collection_name")
        self._firebase = firebase_service or get_firebase_service()

    @property
    def use_firestore(self) -> bool:
        return self._firebase.is_available and self._firebase.firestore_client is not None

    def _collection_ref(self) -> Any:
        return self._firebase.firestore_client.collection(self.collection_name)

    def _mem_collection(self) -> Dict[str, Dict[str, Any]]:
        with _MEMORY_LOCK:
            return _MEMORY_STORE.setdefault(self.collection_name, {})

    def create(self, data: Dict[str, Any], doc_id: Optional[str] = None) -> Dict[str, Any]:
        """Insert a document and return the persisted record with id."""
        record_id = doc_id or data.get("id") or str(uuid.uuid4())
        now = utc_now_iso()
        payload = copy.deepcopy(data)
        payload["id"] = record_id
        payload.setdefault("created_at", now)
        payload.setdefault("updated_at", now)

        if self.use_firestore:
            try:
                self._collection_ref().document(record_id).set(payload)
                return copy.deepcopy(payload)
            except Exception as exc:
                logger.error("Firestore create failed in %s: %s", self.collection_name, exc)
                raise RuntimeError(f"Database write error in {self.collection_name}") from exc

        with _MEMORY_LOCK:
            self._mem_collection()[record_id] = payload
        return copy.deepcopy(payload)

    def get_by_id(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a single document by ID."""
        if not doc_id:
            return None
        if self.use_firestore:
            try:
                snap = self._collection_ref().document(doc_id).get()
                if not snap.exists:
                    return None
                data = snap.to_dict() or {}
                data.setdefault("id", snap.id)
                return data
            except Exception as exc:
                logger.error("Firestore get_by_id failed in %s: %s", self.collection_name, exc)
                raise RuntimeError(f"Database read error in {self.collection_name}") from exc

        with _MEMORY_LOCK:
            found = self._mem_collection().get(doc_id)
            return copy.deepcopy(found) if found is not None else None

    def update(self, doc_id: str, patch: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update an existing document and return the updated version."""
        clean_patch = {k: v for k, v in patch.items() if v is not None}
        clean_patch["updated_at"] = utc_now_iso()

        if self.use_firestore:
            try:
                doc_ref = self._collection_ref().document(doc_id)
                if not doc_ref.get().exists:
                    return None
                doc_ref.update(clean_patch)
                return self.get_by_id(doc_id)
            except Exception as exc:
                logger.error("Firestore update failed in %s: %s", self.collection_name, exc)
                raise RuntimeError(f"Database update error in {self.collection_name}") from exc

        with _MEMORY_LOCK:
            col = self._mem_collection()
            existing = col.get(doc_id)
            if existing is None:
                return None
            updated = copy.deepcopy(existing)
            updated.update(copy.deepcopy(clean_patch))
            col[doc_id] = updated
            return copy.deepcopy(updated)

    def delete(self, doc_id: str) -> bool:
        """Delete a document by ID. Returns True if it existed."""
        if self.use_firestore:
            try:
                doc_ref = self._collection_ref().document(doc_id)
                if not doc_ref.get().exists:
                    return False
                doc_ref.delete()
                return True
            except Exception as exc:
                logger.error("Firestore delete failed in %s: %s", self.collection_name, exc)
                raise RuntimeError(f"Database delete error in {self.collection_name}") from exc

        with _MEMORY_LOCK:
            col = self._mem_collection()
            if doc_id in col:
                del col[doc_id]
                return True
            return False

    def list_paginated(
        self,
        filters: Optional[Dict[str, Any]] = None,
        order_by: Optional[str] = "created_at",
        descending: bool = True,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[Dict[str, Any]], int]:
        """List matching documents with optional equality filters, sorting, and pagination."""
        active_filters = {k: v for k, v in (filters or {}).items() if v is not None}

        if self.use_firestore:
            try:
                query: Any = self._collection_ref()
                for field_name, field_val in active_filters.items():
                    query = query.where(filter=FieldFilter(field_name, "==", field_val))
                docs = [
                    {**(snap.to_dict() or {}), "id": snap.id}
                    for snap in query.stream()
                ]
            except Exception as exc:
                logger.error("Firestore query failed in %s: %s", self.collection_name, exc)
                raise RuntimeError(f"Database query error in {self.collection_name}") from exc
        else:
            with _MEMORY_LOCK:
                docs = [
                    copy.deepcopy(item)
                    for item in self._mem_collection().values()
                    if all(item.get(k) == v for k, v in active_filters.items())
                ]

        if order_by:
            docs.sort(key=lambda item: str(item.get(order_by, "")), reverse=descending)

        total = len(docs)
        sliced = docs[offset : offset + limit] if limit > 0 else docs[offset:]
        return sliced, total

    def list_all(
        self,
        filters: Optional[Dict[str, Any]] = None,
        order_by: Optional[str] = "created_at",
        descending: bool = True,
    ) -> List[Dict[str, Any]]:
        """Convenience method returning all matching records."""
        items, _ = self.list_paginated(
            filters=filters,
            order_by=order_by,
            descending=descending,
            limit=0,
            offset=0,
        )
        return items
