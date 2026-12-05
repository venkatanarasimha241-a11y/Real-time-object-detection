"""Evaluate and calibrate the YuNet + SFace AI pipeline on Kaggle's images-dataset.

Uses `pavansanagapati/images-dataset` (`human/` positive images vs non-human categories)
to measure detection rate, quality pass rate, false-positive rate on non-human scenes,
and SFace self-similarity vs cross-person cosine similarity.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Dict, List

import cv2
import kagglehub
import numpy as np

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai.embeddings.embedder import SFaceEmbedder
from ai.preprocessing.image_utils import validate_face_quality
from ai.recognition.detector import YuNetFaceDetector
from ai.recognition.matcher import cosine_similarity
from backend.config import get_settings


def main() -> None:
    settings = get_settings()
    dataset_root = Path(kagglehub.dataset_download("pavansanagapati/images-dataset"))
    data_dir = dataset_root / "data"
    if not data_dir.exists():
        data_dir = dataset_root

    detector = YuNetFaceDetector(
        settings.ai_detector_model_path,
        score_threshold=settings.face_detection_confidence,
        max_faces=settings.max_faces_per_frame,
    )
    embedder = SFaceEmbedder(settings.ai_recognizer_model_path)

    human_dir = data_dir / "human"
    human_images = sorted(
        [p for p in human_dir.glob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}]
    )

    non_human_images: List[Path] = []
    for folder_name in ("cars", "cats", "dogs", "flowers", "horses", "bike"):
        sub = data_dir / folder_name
        if sub.is_dir():
            files = sorted(
                [p for p in sub.glob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}]
            )
            non_human_images.extend(files[:35])

    human_faces_detected = 0
    quality_passed = 0
    embeddings: List[np.ndarray] = []
    self_similarities: List[float] = []
    t0 = time.perf_counter()

    for img_path in human_images:
        frame = cv2.imread(str(img_path))
        if frame is None:
            continue
        faces = detector.detect(frame)
        if not faces:
            continue
        human_faces_detected += 1
        top_face = faces[0]
        ok, _ = validate_face_quality(
            frame,
            top_face.bbox,
            min_face_size=settings.min_face_size,
            min_blur_variance=settings.min_blur_variance,
        )
        if ok:
            quality_passed += 1
        vec = embedder.embed_face(frame, raw_detection_row=top_face.raw_row, bbox=top_face.bbox)
        embeddings.append(vec)

        # Measure self-similarity under horizontal flip (pose/lighting invariance check)
        flipped = cv2.flip(frame, 1)
        flip_faces = detector.detect(flipped)
        if flip_faces:
            vec_flip = embedder.embed_face(
                flipped, raw_detection_row=flip_faces[0].raw_row, bbox=flip_faces[0].bbox
            )
            self_similarities.append(cosine_similarity(vec, vec_flip))

    # Cross-person similarity across distinct human images
    cross_similarities: List[float] = []
    for i in range(min(len(embeddings), 40)):
        for j in range(i + 1, min(len(embeddings), 40)):
            cross_similarities.append(cosine_similarity(embeddings[i], embeddings[j]))

    # Non-human false-positive check
    non_human_fp = 0
    for img_path in non_human_images:
        frame = cv2.imread(str(img_path))
        if frame is None:
            continue
        if detector.detect(frame):
            non_human_fp += 1

    elapsed_s = time.perf_counter() - t0
    report: Dict[str, object] = {
        "dataset": "pavansanagapati/images-dataset",
        "dataset_path": str(dataset_root),
        "human_images_evaluated": len(human_images),
        "human_images_with_face_detected": human_faces_detected,
        "faces_passing_quality_gate": quality_passed,
        "embeddings_extracted": len(embeddings),
        "non_human_images_evaluated": len(non_human_images),
        "non_human_false_positives": non_human_fp,
        "mean_self_similarity_flipped": round(float(np.mean(self_similarities)), 4)
        if self_similarities
        else None,
        "mean_cross_person_similarity": round(float(np.mean(cross_similarities)), 4)
        if cross_similarities
        else None,
        "max_cross_person_similarity": round(float(np.max(cross_similarities)), 4)
        if cross_similarities
        else None,
        "configured_match_threshold": settings.face_match_threshold,
        "configured_review_threshold": settings.face_review_threshold,
        "elapsed_seconds": round(elapsed_s, 2),
    }

    out_path = ROOT_DIR / "dataset" / "kaggle_evaluation_report.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
