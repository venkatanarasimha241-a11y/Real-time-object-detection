"""Pretrained YuNet face detector with pluggable base interface."""

from __future__ import annotations

import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import numpy as np

from ai.models.model_loader import YUNET_URL, ensure_model_file


@dataclass
class FaceDetection:
    """Single detected face bounding box, confidence, and optional raw landmark row."""

    bbox: Tuple[int, int, int, int]  # (x, y, width, height)
    confidence: float
    raw_row: Optional[np.ndarray] = None


class BaseFaceDetector(ABC):
    """Abstract interface for swappable face detectors (YuNet, MediaPipe, etc.)."""

    @abstractmethod
    def detect(self, frame: np.ndarray) -> List[FaceDetection]:
        """Detect zero, one, or multiple faces in a BGR image frame."""


class YuNetFaceDetector(BaseFaceDetector):
    """OpenCV YuNet CNN face + 5-landmark detector."""

    def __init__(
        self,
        model_path: str | Path,
        score_threshold: float = 0.65,
        nms_threshold: float = 0.3,
        max_faces: int = 10,
        max_inference_width: int = 960,
    ) -> None:
        self._model_path = ensure_model_file(Path(model_path), YUNET_URL)
        self._score_threshold = score_threshold
        self._nms_threshold = nms_threshold
        self._max_faces = max_faces
        self._max_inference_width = max_inference_width
        self._detector = cv2.FaceDetectorYN.create(
            str(self._model_path),
            "",
            (320, 320),
            score_threshold,
            nms_threshold,
            5000,
        )
        self._lock = threading.Lock()

    def detect(self, frame: np.ndarray) -> List[FaceDetection]:
        if frame is None or frame.size == 0 or len(frame.shape) < 2:
            return []

        orig_h, orig_w = frame.shape[:2]
        if orig_w < 20 or orig_h < 20:
            return []

        scale = 1.0
        infer_frame = frame
        if orig_w > self._max_inference_width:
            scale = self._max_inference_width / float(orig_w)
            new_w = self._max_inference_width
            new_h = max(20, int(round(orig_h * scale)))
            infer_frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)

        h, w = infer_frame.shape[:2]
        with self._lock:
            self._detector.setInputSize((w, h))
            _, faces = self._detector.detect(infer_frame)

        if faces is None or len(faces) == 0:
            return []

        detections: List[FaceDetection] = []
        inv_scale = 1.0 / scale
        for row in faces[: self._max_faces]:
            raw = np.asarray(row, dtype=np.float32).copy()
            if scale != 1.0:
                # Scale bbox (0:4) and 5 landmarks (4:14) back to original frame dimensions.
                raw[:14] *= inv_scale

            x = max(0, int(round(float(raw[0]))))
            y = max(0, int(round(float(raw[1]))))
            bw = max(0, int(round(float(raw[2]))))
            bh = max(0, int(round(float(raw[3]))))
            # Clamp inside frame boundaries
            bw = min(bw, orig_w - x)
            bh = min(bh, orig_h - y)
            conf = float(raw[14])

            if bw <= 0 or bh <= 0 or conf < self._score_threshold:
                continue

            detections.append(
                FaceDetection(
                    bbox=(x, y, bw, bh),
                    confidence=conf,
                    raw_row=raw,
                )
            )

        # Sort largest faces first
        detections.sort(key=lambda d: d.bbox[2] * d.bbox[3], reverse=True)
        return detections
