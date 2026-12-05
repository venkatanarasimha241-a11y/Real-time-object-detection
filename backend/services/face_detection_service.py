"""Face detection service wrapping the pluggable AI detector."""

from __future__ import annotations

from functools import lru_cache
from typing import List, Optional

import numpy as np

from ai.recognition.detector import BaseFaceDetector, FaceDetection, YuNetFaceDetector
from backend.config import Settings, get_settings
from backend.utils.logger import get_app_logger

logger = get_app_logger("smart_campus.face_detection")


class FaceDetectionService:
    """Provides resilient face detection with graceful error handling."""

    def __init__(
        self,
        detector: Optional[BaseFaceDetector] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._detector = detector
        self._load_error: Optional[str] = None

    def _get_detector(self) -> BaseFaceDetector:
        if self._detector is not None:
            return self._detector
        try:
            self._detector = YuNetFaceDetector(
                model_path=self._settings.ai_detector_model_path,
                score_threshold=self._settings.face_detection_confidence,
                max_faces=self._settings.max_faces_per_frame,
            )
            self._load_error = None
            return self._detector
        except Exception as exc:
            self._load_error = str(exc)
            logger.error("Failed to load face detection model: %s", exc)
            raise RuntimeError("Face detection model is currently unavailable.") from exc

    @property
    def is_ready(self) -> bool:
        try:
            self._get_detector()
            return True
        except RuntimeError:
            return False

    def detect_faces(self, frame: np.ndarray) -> List[FaceDetection]:
        """Detect all faces in a BGR image frame. Never crashes on malformed frames."""
        if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
            return []
        detector = self._get_detector()
        try:
            return detector.detect(frame)
        except Exception as exc:
            logger.warning("Face detection failed on frame: %s", exc)
            return []


@lru_cache(maxsize=1)
def get_face_detection_service() -> FaceDetectionService:
    return FaceDetectionService()
