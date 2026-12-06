"""Danger zone detection service combining fast OpenCV hazard detection with optional OwlViT prompts."""

from __future__ import annotations

from functools import lru_cache
from typing import List, Optional

import numpy as np

from ai.recognition.danger_detector import (
    DEFAULT_HAZARD_LABELS,
    DangerZoneDetection,
    OpenCVDangerZoneDetector,
)
from backend.config import Settings, get_settings
from backend.services.object_detection_service import get_object_detection_service
from backend.utils.logger import get_app_logger

logger = get_app_logger("smart_campus.danger_zone")


class DangerZoneService:
    """Detects environmental danger zones (Fire, Manhole Pits, Rivers, Canals, Cyclones, etc.)."""

    def __init__(
        self,
        cv_detector: Optional[OpenCVDangerZoneDetector] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self._cv_detector = cv_detector or OpenCVDangerZoneDetector()
        self._settings = settings or get_settings()

    def detect_hazards(
        self,
        frame: np.ndarray,
        use_owlvit: bool = False,
    ) -> List[DangerZoneDetection]:
        """Detect danger zones in frame; optionally augments with OwlViT zero-shot hazard prompts."""
        if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
            return []
        try:
            hazards = self._cv_detector.detect(frame)
            if use_owlvit and self._settings.object_detector_backend == "owlvit":
                obj_svc = get_object_detection_service()
                zero_shot = obj_svc.detect_objects(frame, labels=DEFAULT_HAZARD_LABELS)
                for item in zero_shot:
                    hazards.append(
                        DangerZoneDetection(
                            hazard_type=item.label,
                            severity="CRITICAL",
                            confidence=item.confidence,
                            bbox=item.bbox,
                        )
                    )
            hazards.sort(key=lambda h: h.confidence, reverse=True)
            return hazards[:10]
        except Exception as exc:
            logger.warning("Danger zone detection failed gracefully: %s", exc)
            return []


@lru_cache(maxsize=1)
def get_danger_zone_service() -> DangerZoneService:
    return DangerZoneService()
