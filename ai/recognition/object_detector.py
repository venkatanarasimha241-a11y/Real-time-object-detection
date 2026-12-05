"""Open-vocabulary object detection module supporting pens, books, pencils, cloth, and campus items."""

from __future__ import annotations

import os
import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

# Prevent transformers from importing TensorFlow when only PyTorch is needed.
os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("TRANSFORMERS_NO_TF", "1")


DEFAULT_CAMPUS_OBJECT_LABELS: List[str] = [
    "pen",
    "pencil",
    "book",
    "notebook",
    "cloth",
    "shirt",
    "backpack",
    "laptop",
    "cell phone",
    "water bottle",
    "glasses",
    "id card",
    "watch",
    "headphones",
    "scissors",
    "cup",
    "keys",
]


@dataclass(frozen=True)
class ObjectDetection:
    """Single detected object bounding box, label, and confidence score."""

    label: str
    confidence: float
    bbox: Tuple[int, int, int, int]  # (x, y, width, height)


class BaseObjectDetector(ABC):
    """Abstract interface for swappable object detection models."""

    @abstractmethod
    def detect(
        self,
        frame: np.ndarray,
        labels: Optional[List[str]] = None,
    ) -> List[ObjectDetection]:
        """Detect objects in a BGR frame and return labeled bounding boxes."""


class YOLOOpenCVObjectDetector(BaseObjectDetector):
    """Fast real-time YOLOv4-tiny object detector running natively on OpenCV DNN."""

    def __init__(
        self,
        cfg_path: str | Path,
        weights_path: str | Path,
        names_path: str | Path,
        score_threshold: float = 0.35,
        nms_threshold: float = 0.45,
        max_objects: int = 12,
        input_size: Tuple[int, int] = (416, 416),
    ) -> None:
        cfg = Path(cfg_path)
        weights = Path(weights_path)
        names = Path(names_path)
        if not cfg.is_file() or not weights.is_file() or not names.is_file():
            raise FileNotFoundError(
                "YOLO model files missing. Run scripts/download_models.py first."
            )

        self._class_names = [
            line.strip()
            for line in names.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        net = cv2.dnn.readNetFromDarknet(str(cfg), str(weights))
        self._model = cv2.dnn_DetectionModel(net)
        self._model.setInputParams(size=input_size, scale=1.0 / 255.0, swapRB=True)
        self._score_threshold = score_threshold
        self._nms_threshold = nms_threshold
        self._max_objects = max_objects
        self._lock = threading.Lock()

    def detect(
        self,
        frame: np.ndarray,
        labels: Optional[List[str]] = None,
    ) -> List[ObjectDetection]:
        if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
            return []

        allowed = (
            {lbl.strip().lower() for lbl in labels if lbl.strip()}
            if labels
            else None
        )

        with self._lock:
            class_ids, confidences, boxes = self._model.detect(
                frame,
                confThreshold=self._score_threshold,
                nmsThreshold=self._nms_threshold,
            )

        if class_ids is None or len(class_ids) == 0:
            return []

        detections: List[ObjectDetection] = []
        for cid, conf, box in zip(
            np.asarray(class_ids).flatten(),
            np.asarray(confidences).flatten(),
            boxes,
        ):
            idx = int(cid)
            raw_name = (
                self._class_names[idx] if 0 <= idx < len(self._class_names) else f"object_{idx}"
            )
            if allowed is not None and raw_name.lower() not in allowed:
                continue
            x, y, w, h = [int(v) for v in box]
            detections.append(
                ObjectDetection(
                    label=raw_name.title(),
                    confidence=round(float(conf), 4),
                    bbox=(max(0, x), max(0, y), max(1, w), max(1, h)),
                )
            )

        detections.sort(key=lambda d: d.confidence, reverse=True)
        return detections[: self._max_objects]


class OwlViTObjectDetector(BaseObjectDetector):
    """Pretrained Google OwlViT zero-shot open-vocabulary object detector."""

    def __init__(
        self,
        model_name: str = "google/owlvit-base-patch32",
        score_threshold: float = 0.14,
        max_objects: int = 10,
        default_labels: Optional[List[str]] = None,
    ) -> None:
        import torch
        from transformers import OwlViTForObjectDetection, OwlViTProcessor

        self._torch = torch
        self._score_threshold = score_threshold
        self._max_objects = max_objects
        self._default_labels = default_labels or list(DEFAULT_CAMPUS_OBJECT_LABELS)
        self._processor = OwlViTProcessor.from_pretrained(model_name)
        self._model = OwlViTForObjectDetection.from_pretrained(model_name)
        self._model.eval()
        self._lock = threading.Lock()

    def detect(
        self,
        frame: np.ndarray,
        labels: Optional[List[str]] = None,
    ) -> List[ObjectDetection]:
        if frame is None or not isinstance(frame, np.ndarray) or frame.size == 0:
            return []

        active_labels = [lbl.strip().lower() for lbl in (labels or self._default_labels) if lbl.strip()]
        if not active_labels:
            return []

        orig_h, orig_w = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(rgb)

        with self._lock:
            inputs = self._processor(text=[active_labels], images=pil_img, return_tensors="pt")
            with self._torch.no_grad():
                outputs = self._model(**inputs)

            target_sizes = self._torch.tensor([[orig_h, orig_w]])
            processed = self._processor.post_process_object_detection(
                outputs=outputs,
                target_sizes=target_sizes,
                threshold=self._score_threshold,
            )[0]

        boxes = processed["boxes"].cpu().numpy()
        scores = processed["scores"].cpu().numpy()
        label_indices = processed["labels"].cpu().numpy()

        detections: List[ObjectDetection] = []
        for box, score, label_idx in zip(boxes, scores, label_indices):
            x1, y1, x2, y2 = [float(v) for v in box]
            x = max(0, int(round(x1)))
            y = max(0, int(round(y1)))
            w = max(1, int(round(min(orig_w, x2) - x)))
            h = max(1, int(round(min(orig_h, y2) - y)))
            raw_label = active_labels[int(label_idx)]
            pretty_label = raw_label.title()
            detections.append(
                ObjectDetection(
                    label=pretty_label,
                    confidence=round(float(score), 4),
                    bbox=(x, y, w, h),
                )
            )

        detections.sort(key=lambda d: d.confidence, reverse=True)
        return detections[: self._max_objects]
