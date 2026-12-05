"""Unit and API tests for open-vocabulary object detection (pen, book, pencil, cloth, etc.)."""

from __future__ import annotations

from typing import List, Optional

import numpy as np

from ai.recognition.object_detector import (
    BaseObjectDetector,
    ObjectDetection,
    YOLOOpenCVObjectDetector,
)
from backend.config import get_settings
from backend.services.camera_service import CameraService
from backend.services.object_detection_service import ObjectDetectionService
from backend.tests.conftest import SyncASGIClient, get_auth_headers


class _StubObjectDetector(BaseObjectDetector):
    """Deterministic stub verifying CameraService and API object-detection wiring."""

    def detect(
        self,
        frame: np.ndarray,
        labels: Optional[List[str]] = None,
    ) -> List[ObjectDetection]:
        _ = frame
        _ = labels
        return [
            ObjectDetection(label="Book", confidence=0.88, bbox=(20, 30, 110, 140)),
            ObjectDetection(label="Pen", confidence=0.79, bbox=(150, 80, 35, 90)),
        ]


def test_object_detection_service_handles_empty_frames_and_returns_objects() -> None:
    svc = ObjectDetectionService(detector=_StubObjectDetector())
    assert svc.detect_objects(np.array([])) == []

    frame = np.full((240, 320, 3), 220, dtype=np.uint8)
    objs = svc.detect_objects(frame)
    assert len(objs) == 2
    assert objs[0].label == "Book"
    assert objs[1].label == "Pen"


def test_camera_service_returns_detected_objects_with_names(
    sample_blank_data_url: str,
) -> None:
    obj_svc = ObjectDetectionService(detector=_StubObjectDetector())
    cam_svc = CameraService(object_detection_service=obj_svc)
    res = cam_svc.process_frame(
        camera_id="cam-main-gate",
        frame_base64=sample_blank_data_url,
        frame_index=0,
        force_recognize=True,
        detect_objects=True,
    )
    assert res.processed is True
    assert res.objects_detected == 2
    assert [o.label for o in res.objects] == ["Book", "Pen"]


def test_process_frame_api_respects_detect_objects_flag(
    client: SyncASGIClient,
    sample_blank_data_url: str,
) -> None:
    headers = get_auth_headers(client, "admin@campus.edu", "Admin@123")
    resp = client.post(
        "/api/detections/process",
        headers=headers,
        json={
            "camera_id": "cam-main-gate",
            "frame_base64": sample_blank_data_url,
            "frame_index": 0,
            "force_recognize": True,
            "detect_objects": False,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["objects_detected"] == 0
    assert body["objects"] == []


def test_real_yolo_opencv_detector_initializes_and_runs() -> None:
    settings = get_settings()
    yolo = YOLOOpenCVObjectDetector(
        cfg_path=settings.yolo_cfg_path,
        weights_path=settings.yolo_weights_path,
        names_path=settings.yolo_names_path,
        score_threshold=0.35,
    )
    frame = np.full((320, 320, 3), 220, dtype=np.uint8)
    detections = yolo.detect(frame)
    assert isinstance(detections, list)
