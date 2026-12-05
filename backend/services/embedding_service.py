"""Face embedding generation and multi-sample enrollment validation service."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import List, Optional, Tuple

import numpy as np

from ai.embeddings.embedder import BaseFaceEmbedder, SFaceEmbedder, average_embeddings
from ai.preprocessing.image_utils import decode_base64_image, validate_face_quality
from backend.config import Settings, get_settings
from backend.services.face_detection_service import (
    FaceDetectionService,
    get_face_detection_service,
)
from backend.utils.logger import get_app_logger

logger = get_app_logger("smart_campus.embedding")


@dataclass
class EnrollmentEmbeddingResult:
    embedding: List[float]
    images_accepted: int
    images_rejected: int
    quality_notes: List[str]


class EmbeddingService:
    """Extracts validated face embeddings for both enrollment and live recognition."""

    def __init__(
        self,
        embedder: Optional[BaseFaceEmbedder] = None,
        detector_service: Optional[FaceDetectionService] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._embedder = embedder
        self._detector_service = detector_service or get_face_detection_service()

    def _get_embedder(self) -> BaseFaceEmbedder:
        if self._embedder is not None:
            return self._embedder
        try:
            self._embedder = SFaceEmbedder(self._settings.ai_recognizer_model_path)
            return self._embedder
        except Exception as exc:
            logger.error("Failed to load face recognition model: %s", exc)
            raise RuntimeError("Face recognition model is currently unavailable.") from exc

    @property
    def is_ready(self) -> bool:
        try:
            self._get_embedder()
            return True
        except RuntimeError:
            return False

    def generate_embedding_for_face(
        self,
        frame: np.ndarray,
        raw_detection_row: Optional[np.ndarray] = None,
        bbox: Optional[Tuple[int, int, int, int]] = None,
    ) -> np.ndarray:
        """Extract normalized embedding vector for one detected face."""
        embedder = self._get_embedder()
        return embedder.embed_face(
            frame=frame,
            raw_detection_row=raw_detection_row,
            bbox=bbox,
        )

    def process_enrollment_images(
        self,
        base64_images: List[str],
        min_face_size: Optional[int] = None,
        min_blur_variance: Optional[float] = None,
    ) -> EnrollmentEmbeddingResult:
        """Decode, detect, quality-check, and aggregate multiple enrollment images."""
        min_size = min_face_size or self._settings.min_face_size
        min_blur = min_blur_variance or self._settings.min_blur_variance

        vectors: List[np.ndarray] = []
        notes: List[str] = []
        rejected = 0

        for idx, raw_img in enumerate(base64_images, start=1):
            try:
                frame = decode_base64_image(raw_img)
            except ValueError as exc:
                rejected += 1
                notes.append(f"Image {idx}: {exc}")
                continue

            detections = self._detector_service.detect_faces(frame)
            if not detections:
                rejected += 1
                notes.append(f"Image {idx}: No face detected.")
                continue

            if len(detections) > 1:
                rejected += 1
                notes.append(f"Image {idx}: Multiple faces detected ({len(detections)}); provide a single-person photo.")
                continue

            face = detections[0]
            quality_ok, reason = validate_face_quality(
                frame=frame,
                bbox=face.bbox,
                min_face_size=min_size,
                min_blur_variance=min_blur,
            )
            if not quality_ok:
                rejected += 1
                notes.append(f"Image {idx}: {reason}")
                continue

            try:
                vec = self.generate_embedding_for_face(
                    frame=frame,
                    raw_detection_row=face.raw_row,
                    bbox=face.bbox,
                )
                vectors.append(vec)
            except Exception as exc:
                rejected += 1
                notes.append(f"Image {idx}: Failed embedding extraction ({exc}).")

        if not vectors:
            detail = "; ".join(notes) if notes else "No valid face found in submitted images."
            raise ValueError(f"Enrollment rejected: {detail}")

        centroid = average_embeddings(vectors)
        return EnrollmentEmbeddingResult(
            embedding=centroid,
            images_accepted=len(vectors),
            images_rejected=rejected,
            quality_notes=notes,
        )


@lru_cache(maxsize=1)
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()
