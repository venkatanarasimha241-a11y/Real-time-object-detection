"""Image decoding, encoding, face cropping, and frame/face quality checks."""

from __future__ import annotations

import base64
from typing import Tuple

import cv2
import numpy as np


def decode_base64_image(data: str) -> np.ndarray:
    """Decode a base64 image string (with or without data URL prefix) into a BGR ndarray."""
    if not data or not isinstance(data, str):
        raise ValueError("Image payload is empty or invalid.")

    payload = data.strip()
    if "," in payload and payload.lower().startswith("data:image"):
        payload = payload.split(",", 1)[1]

    try:
        raw_bytes = base64.b64decode(payload, validate=True)
    except Exception as exc:
        raise ValueError("Invalid base64 image encoding.") from exc

    if not raw_bytes:
        raise ValueError("Decoded image payload is empty.")

    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    image = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if image is None or image.size == 0:
        raise ValueError("Unable to decode image bytes into a valid frame.")
    return image


def encode_bgr_to_jpeg_bytes(image: np.ndarray, quality: int = 85) -> bytes:
    """Encode a BGR image ndarray to JPEG bytes."""
    success, encoded = cv2.imencode(
        ".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)]
    )
    if not success:
        raise ValueError("Failed to encode image frame as JPEG.")
    return encoded.tobytes()


def crop_face(
    frame: np.ndarray,
    bbox: Tuple[int, int, int, int],
    margin: float = 0.15,
) -> np.ndarray:
    """Safely crop a face bounding box with optional proportional margin."""
    h_img, w_img = frame.shape[:2]
    x, y, w, h = bbox
    pad_w = int(w * margin)
    pad_h = int(h * margin)
    x1 = max(0, x - pad_w)
    y1 = max(0, y - pad_h)
    x2 = min(w_img, x + w + pad_w)
    y2 = min(h_img, y + h + pad_h)
    if x2 <= x1 or y2 <= y1:
        raise ValueError("Invalid bounding box coordinates for crop.")
    return frame[y1:y2, x1:x2]


def validate_face_quality(
    frame: np.ndarray,
    bbox: Tuple[int, int, int, int],
    min_face_size: int = 48,
    min_blur_variance: float = 35.0,
) -> Tuple[bool, str]:
    """Assess face dimensions, sharpness (Laplacian variance), and illumination."""
    _, _, w, h = bbox
    if w < min_face_size or h < min_face_size:
        return False, f"Face too small ({w}x{h}px < {min_face_size}px minimum)."

    try:
        roi = crop_face(frame, bbox, margin=0.05)
    except ValueError:
        return False, "Face region out of frame bounds."

    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    if blur_score < min_blur_variance:
        return False, f"Face frame too blurry (sharpness {blur_score:.1f} < {min_blur_variance:.1f})."

    mean_luma = float(np.mean(gray))
    if mean_luma < 20.0:
        return False, "Face region too dark for reliable recognition."
    if mean_luma > 245.0:
        return False, "Face region overexposed."

    return True, "OK"
