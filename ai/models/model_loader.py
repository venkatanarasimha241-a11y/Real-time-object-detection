"""Pretrained model loading helpers for OpenCV YuNet and SFace."""

from __future__ import annotations

import urllib.request
from pathlib import Path

YUNET_URL = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
SFACE_URL = "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx"


def ensure_model_file(path: Path, download_url: str) -> Path:
    """Verify ONNX model exists locally; download if absent."""
    if path.is_file() and path.stat().st_size > 0:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(download_url, str(path))
    return path
