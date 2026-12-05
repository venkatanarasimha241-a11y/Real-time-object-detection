"""Unit and integration tests for AI detection, preprocessing, embedding, and conservative matching."""

from __future__ import annotations

import cv2
import numpy as np

from ai.embeddings.embedder import SFaceEmbedder, average_embeddings
from ai.preprocessing.image_utils import decode_base64_image, validate_face_quality
from ai.recognition.detector import YuNetFaceDetector
from ai.recognition.matcher import GalleryEntry, match_embedding
from backend.config import get_settings
from backend.models.domain import MatchStatus
from scripts.generate_demo_dataset import create_synthetic_portrait


def test_detector_handles_single_and_multi_face_and_no_face() -> None:
    settings = get_settings()
    detector = YuNetFaceDetector(settings.ai_detector_model_path, score_threshold=0.5)

    # No-face frame
    blank = np.full((360, 360, 3), 230, dtype=np.uint8)
    assert detector.detect(blank) == []

    # Empty/malformed frame does not crash
    assert detector.detect(np.array([])) == []

    # Single face
    p1 = create_synthetic_portrait(11, "SINGLE", (175, 196, 224))
    single_faces = detector.detect(p1)
    assert len(single_faces) == 1
    assert single_faces[0].confidence >= 0.5

    # Two faces side-by-side
    p2 = create_synthetic_portrait(22, "SECOND", (165, 188, 215))
    combined = np.hstack([p1, p2])
    multi_faces = detector.detect(combined)
    assert len(multi_faces) == 2


def test_embedding_generation_and_averaging() -> None:
    settings = get_settings()
    detector = YuNetFaceDetector(settings.ai_detector_model_path, score_threshold=0.5)
    embedder = SFaceEmbedder(settings.ai_recognizer_model_path)

    img = create_synthetic_portrait(11, "EMB", (175, 196, 224))
    faces = detector.detect(img)
    assert len(faces) == 1

    vec = embedder.embed_face(img, raw_detection_row=faces[0].raw_row, bbox=faces[0].bbox)
    assert vec.shape == (128,)
    assert np.isclose(np.linalg.norm(vec), 1.0, atol=1e-4)

    avg = average_embeddings([vec, vec])
    assert len(avg) == 128
    assert np.isclose(np.linalg.norm(np.array(avg, dtype=np.float32)), 1.0, atol=1e-4)


def test_conservative_matching_thresholds() -> None:
    base = np.zeros(128, dtype=np.float32)
    base[0] = 1.0
    other = np.zeros(128, dtype=np.float32)
    other[1] = 1.0
    gallery = [GalleryEntry(person_id="p1", embedding=base)]

    # Strong match -> MATCHED
    probe_match = np.zeros(128, dtype=np.float32)
    probe_match[0] = 0.9
    probe_match[2] = float(np.sqrt(1.0 - 0.81))
    d1 = match_embedding(probe_match, gallery, match_threshold=0.45, review_threshold=0.34)
    assert d1.match_status == MatchStatus.MATCHED
    assert d1.person_id == "p1"

    # Borderline score -> REVIEW_REQUIRED (not forced into MATCHED)
    probe_review = np.zeros(128, dtype=np.float32)
    probe_review[0] = 0.39
    probe_review[2] = float(np.sqrt(1.0 - 0.39 * 0.39))
    d2 = match_embedding(probe_review, gallery, match_threshold=0.45, review_threshold=0.34)
    assert d2.match_status == MatchStatus.REVIEW_REQUIRED

    # Unrelated embedding -> UNRECOGNIZED
    d3 = match_embedding(other, gallery, match_threshold=0.45, review_threshold=0.34)
    assert d3.match_status == MatchStatus.UNRECOGNIZED
    assert d3.person_id is None


def test_image_decoding_and_quality_validation(sample_face_data_url: str) -> None:
    img = decode_base64_image(sample_face_data_url)
    assert img.shape[0] == 360

    # Small face fails quality check
    ok_small, msg_small = validate_face_quality(img, (10, 10, 20, 20), min_face_size=48)
    assert not ok_small
    assert "small" in msg_small.lower()

    # Overly blurred image fails sharpness check
    blurred = cv2.GaussianBlur(img, (55, 55), 25)
    ok_blur, msg_blur = validate_face_quality(blurred, (80, 60, 180, 220), min_blur_variance=35.0)
    assert not ok_blur
    assert "blurry" in msg_blur.lower()
