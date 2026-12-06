"""Object detection service supporting fast OpenCV YOLO and optional OwlViT open-vocabulary models."""

from __future__ import annotations

from functools import lru_cache
from typing import List, Optional

import numpy as np

from ai.recognition.object_detector import (
    BaseObjectDetector,
    ObjectDetection,
    OwlViTObjectDetector,
    YOLOOpenCVObjectDetector,
)
from backend.config import Settings, get_settings
from backend.utils.logger import get_app_logger

logger = get_app_logger("smart_campus.object_detection")


class ObjectDetectionService:
    """Provides resilient object detection (YOLO via OpenCV DNN by default, or OwlViT)."""

    def __init__(
        self,
        detector: Optional[BaseObjectDetector] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._detector = detector
        self._backends: dict[str, BaseObjectDetector] = {}
        self._load_error: Optional[str] = None

    def _get_detector(self, backend_override: Optional[str] = None) -> BaseObjectDetector:
        if self._detector is not None and not backend_override:
            return self._detector
        chosen = (backend_override or self._settings.object_detector_backend).lower()
        if chosen in self._backends:
            return self._backends[chosen]
        try:
            if chosen == "owlvit":
                det: BaseObjectDetector = OwlViTObjectDetector(
                    model_name=self._settings.object_detection_model,
                    score_threshold=self._settings.object_detection_threshold,
                    default_labels=self._settings.object_detection_labels,
                )
            else:
                det = YOLOOpenCVObjectDetector(
                    cfg_path=self._settings.yolo_cfg_path,
                    weights_path=self._settings.yolo_weights_path,
                    names_path=self._settings.yolo_names_path,
                    score_threshold=self._settings.yolo_confidence_threshold,
                )
            self._backends[chosen] = det
            self._load_error = None
            return det
        except Exception as exc:
            self._load_error = str(exc)
            logger.warning("Failed to load object detector (%s): %s", chosen, exc)
            raise RuntimeError("Object detection model is currently unavailable.") from exc

    def detect_objects(
        self,
        frame: np.ndarray,
        labels: Optional[List[str]] = None,
        backend_override: Optional[str] = None,
    ) -> List[ObjectDetection]:
        """Detect objects in a BGR frame without crashing on errors."""
        if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
            return []
        try:
            detector = self._get_detector(backend_override=backend_override)
            return detector.detect(frame, labels=labels)
        except Exception as exc:
            logger.warning("Object detection skipped on frame: %s", exc)
            return []


@lru_cache(maxsize=1)
def get_object_detection_service() -> ObjectDetectionService:
    return ObjectDetectionService()
