"""Download required OpenCV Zoo ONNX models if missing."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai.models.model_loader import SFACE_URL, YUNET_URL, ensure_model_file


def main() -> None:
    models_dir = ROOT_DIR / "ai" / "models"
    yunet = ensure_model_file(models_dir / "face_detection_yunet_2023mar.onnx", YUNET_URL)
    sface = ensure_model_file(models_dir / "face_recognition_sface_2021dec.onnx", SFACE_URL)
    print(f"Verified YuNet model: {yunet} ({yunet.stat().st_size} bytes)")
    print(f"Verified SFace model: {sface} ({sface.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
