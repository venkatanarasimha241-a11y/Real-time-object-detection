"""Identity matching service with cached gallery embeddings and conservative thresholds."""

from __future__ import annotations

import threading
from functools import lru_cache
from typing import Dict, List, Optional

import numpy as np

from ai.recognition.matcher import GalleryEntry, MatchDecision, match_embedding
from backend.config import Settings, get_settings
from backend.repositories.person_repository import PersonRepository
from backend.repositories.system_repositories import SettingsRepository


class MatchingService:
    """Compares live face embeddings against enrolled active person embeddings."""

    def __init__(
        self,
        person_repo: Optional[PersonRepository] = None,
        settings_repo: Optional[SettingsRepository] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self._person_repo = person_repo or PersonRepository()
        self._settings_repo = settings_repo or SettingsRepository()
        self._settings = settings or get_settings()
        self._lock = threading.RLock()
        self._gallery_cache: Optional[List[GalleryEntry]] = None
        self._person_meta_cache: Dict[str, Dict] = {}

    def invalidate_cache(self) -> None:
        """Invalidate cached embeddings after any person create/update/delete."""
        with self._lock:
            self._gallery_cache = None
            self._person_meta_cache = {}

    def _ensure_gallery(self) -> List[GalleryEntry]:
        with self._lock:
            if self._gallery_cache is not None:
                return self._gallery_cache

            records = self._person_repo.list_active_with_embeddings()
            gallery: List[GalleryEntry] = []
            meta: Dict[str, Dict] = {}
            for person in records:
                raw_emb = person.get("embedding")
                if not raw_emb:
                    continue
                vec = np.asarray(raw_emb, dtype=np.float32).reshape(-1)
                norm = float(np.linalg.norm(vec))
                if norm <= 1e-8:
                    continue
                unit_vec = vec / norm
                pid = str(person["id"])
                gallery.append(GalleryEntry(person_id=pid, embedding=unit_vec))
                meta[pid] = {
                    "id": pid,
                    "college_id": person.get("college_id"),
                    "name": person.get("name"),
                    "role": person.get("role"),
                    "department_id": person.get("department_id"),
                    "status": person.get("status"),
                }

            self._gallery_cache = gallery
            self._person_meta_cache = meta
            return self._gallery_cache

    def _get_thresholds(self) -> tuple[float, float]:
        saved = self._settings_repo.get_by_id("default")
        if saved:
            return (
                float(saved.get("face_match_threshold", self._settings.face_match_threshold)),
                float(saved.get("face_review_threshold", self._settings.face_review_threshold)),
            )
        return self._settings.face_match_threshold, self._settings.face_review_threshold

    def match(self, probe_embedding: np.ndarray) -> tuple[MatchDecision, Optional[Dict]]:
        """Match a face embedding against registered active persons."""
        gallery = self._ensure_gallery()
        match_thr, review_thr = self._get_thresholds()
        decision = match_embedding(
            probe=probe_embedding,
            gallery=gallery,
            match_threshold=match_thr,
            review_threshold=review_thr,
        )
        person_meta = (
            self._person_meta_cache.get(decision.person_id)
            if decision.person_id
            else None
        )
        return decision, person_meta


@lru_cache(maxsize=1)
def get_matching_service() -> MatchingService:
    return MatchingService()
