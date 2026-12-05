"""Pretrained face embedding generator using OpenCV SFace with pluggable base interface."""

from __future__ import annotations

import threading
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional

import cv2
import numpy as np

from ai.models.model_loader import SFACE_URL, ensure_model_file


class BaseFaceEmbedder(ABC):
    """Abstract interface so face-recognition backbones can be swapped cleanly."""

    @abstractmethod
    def embed_face(
        self,
        frame: np.ndarray,
        raw_detection_row: Optional[np.ndarray] = None,
        bbox: Optional[tuple[int, int, int, int]] = None,
    ) -> np.ndarray:
        """Return an L2-normalized 1D float32 face embedding vector."""


class SFaceEmbedder(BaseFaceEmbedder):
    """Pretrained OpenCV SFace ONNX embedding extractor (128-D L2-normalized)."""

    def __init__(self, model_path: str | Path) -> None:
        self._model_path = ensure_model_file(Path(model_path), SFACE_URL)
        self._recognizer = cv2.FaceRecognizerSF.create(str(self._model_path), "")
        self._lock = threading.Lock()

    def embed_face(
        self,
        frame: np.ndarray,
        raw_detection_row: Optional[np.ndarray] = None,
        bbox: Optional[tuple[int, int, int, int]] = None,
    ) -> np.ndarray:
        if frame is None or frame.size == 0:
            raise ValueError("Cannot extract embedding from empty frame.")

        with self._lock:
            if raw_detection_row is not None:
                aligned = self._recognizer.alignCrop(frame, raw_detection_row)
            elif bbox is not None:
                x, y, w, h = bbox
                h_img, w_img = frame.shape[:2]
                x1, y1 = max(0, x), max(0, y)
                x2, y2 = min(w_img, x + w), min(h_img, y + h)
                crop = frame[y1:y2, x1:x2]
                if crop.size == 0:
                    raise ValueError("Empty face crop.")
                aligned = cv2.resize(crop, (112, 112))
            else:
                aligned = cv2.resize(frame, (112, 112))

            feature = self._recognizer.feature(aligned)

        vector = np.asarray(feature, dtype=np.float32).reshape(-1)
        norm = float(np.linalg.norm(vector))
        if norm <= 1e-8:
            raise ValueError("Generated zero-norm face embedding.")
        return vector / norm


def average_embeddings(embeddings: List[np.ndarray]) -> List[float]:
    """Compute L2-normalized centroid embedding across multiple enrollment images."""
    if not embeddings:
        raise ValueError("At least one valid face embedding is required.")
    stacked = np.stack([np.asarray(e, dtype=np.float32).reshape(-1) for e in embeddings], axis=0)
    mean_vec = np.mean(stacked, axis=0)
    norm = float(np.linalg.norm(mean_vec))
    if norm <= 1e-8:
        raise ValueError("Combined enrollment embedding has zero norm.")
    normalized = mean_vec / norm
    return [float(x) for x in normalized.tolist()]
