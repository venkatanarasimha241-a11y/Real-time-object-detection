"""Download required OpenCV CNN (YuNet, SFace) and YOLO (YOLOv4-tiny) models if missing."""

from __future__ import annotations

import sys
from pathlib import Path

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai.models.model_loader import SFACE_URL, YUNET_URL, ensure_model_file

YOLO_FILES = {
    "yolov4-tiny.cfg": "https://raw.githubusercontent.com/AlexeyAB/darknet/master/cfg/yolov4-tiny.cfg",
    "yolov4-tiny.weights": "https://github.com/AlexeyAB/darknet/releases/download/darknet_yolo_v4_pre/yolov4-tiny.weights",
    "coco.names": "https://raw.githubusercontent.com/pjreddie/darknet/master/data/coco.names",
}


def main() -> None:
    models_dir = ROOT_DIR / "ai" / "models"
    models_dir.mkdir(parents=True, exist_ok=True)

    yunet = ensure_model_file(models_dir / "face_detection_yunet_2023mar.onnx", YUNET_URL)
    sface = ensure_model_file(models_dir / "face_recognition_sface_2021dec.onnx", SFACE_URL)
    print(f"Verified YuNet model: {yunet} ({yunet.stat().st_size} bytes)")
    print(f"Verified SFace model: {sface} ({sface.stat().st_size} bytes)")

    for filename, url in YOLO_FILES.items():
        target = models_dir / filename
        if not target.is_file() or target.stat().st_size == 0:
            resp = requests.get(url, timeout=60, allow_redirects=True)
            resp.raise_for_status()
            target.write_bytes(resp.content)
        print(f"Verified YOLO file: {target} ({target.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
