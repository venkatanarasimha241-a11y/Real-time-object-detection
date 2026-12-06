"""Camera frame processing pipeline service.

Coordinates frame skip, recognition interval throttling, face detection,
quality checks, embedding extraction, matching, snapshot persistence, and routing.
"""

from __future__ import annotations

import threading
import time
import uuid
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

from ai.preprocessing.image_utils import (
    crop_face,
    decode_base64_image,
    encode_bgr_to_jpeg_bytes,
    validate_face_quality,
)
from backend.config import Settings, get_settings
from backend.models.domain import MatchStatus
from backend.repositories.camera_repository import CameraRepository
from backend.repositories.system_repositories import SettingsRepository
from ai.recognition.danger_detector import is_person_near_hazard
from backend.schemas.common import (
    BoundingBox,
    DangerZoneResult,
    FaceMatchResult,
    ObjectDetectionResult,
    ProcessFrameResponse,
)
from backend.services.danger_zone_service import (
    DangerZoneService,
    get_danger_zone_service,
)
from backend.services.embedding_service import EmbeddingService, get_embedding_service
from backend.services.face_detection_service import (
    FaceDetectionService,
    get_face_detection_service,
)
from backend.services.firebase_service import FirebaseService, get_firebase_service
from backend.services.matching_service import MatchingService, get_matching_service
from backend.services.object_detection_service import (
    ObjectDetectionService,
    get_object_detection_service,
)
from backend.services.routing_service import RoutingService, get_routing_service
from backend.utils.logger import get_app_logger

logger = get_app_logger("smart_campus.camera_pipeline")


class CameraService:
    """Orchestrates live browser webcam or IP camera frame processing."""

    def __init__(
        self,
        camera_repo: Optional[CameraRepository] = None,
        settings_repo: Optional[SettingsRepository] = None,
        detection_service: Optional[FaceDetectionService] = None,
        embedding_service: Optional[EmbeddingService] = None,
        matching_service: Optional[MatchingService] = None,
        routing_service: Optional[RoutingService] = None,
        firebase_service: Optional[FirebaseService] = None,
        object_detection_service: Optional[ObjectDetectionService] = None,
        danger_zone_service: Optional[DangerZoneService] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self._camera_repo = camera_repo or CameraRepository()
        self._settings_repo = settings_repo or SettingsRepository()
        self._detection_service = detection_service or get_face_detection_service()
        self._embedding_service = embedding_service or get_embedding_service()
        self._matching_service = matching_service or get_matching_service()
        self._routing_service = routing_service or get_routing_service()
        self._firebase_service = firebase_service or get_firebase_service()
        self._object_detection_service = (
            object_detection_service or get_object_detection_service()
        )
        self._danger_zone_service = danger_zone_service or get_danger_zone_service()
        self._settings = settings or get_settings()
        self._last_recognition_ts: Dict[str, float] = {}
        self._last_object_ts: Dict[str, float] = {}
        self._lock = threading.Lock()

    def _runtime_tuning(self) -> Dict[str, float]:
        saved = self._settings_repo.get_by_id("default") or {}
        return {
            "frame_skip": int(saved.get("frame_skip", self._settings.frame_skip)),
            "recognition_interval": float(
                saved.get("recognition_interval", self._settings.recognition_interval)
            ),
            "min_face_size": int(saved.get("min_face_size", self._settings.min_face_size)),
            "save_snapshots": bool(
                saved.get(
                    "save_unrecognized_snapshots",
                    self._settings.save_unrecognized_snapshots,
                )
            ),
        }

    def _save_snapshot(self, frame, bbox, camera_id: str) -> Optional[str]:
        """Store an unrecognized face crop to Firebase Storage or local snapshot folder."""
        try:
            crop = crop_face(frame, bbox, margin=0.2)
            jpeg_bytes = encode_bgr_to_jpeg_bytes(crop, quality=82)
            filename = f"{camera_id}_{uuid.uuid4().hex[:12]}.jpg"

            if self._firebase_service.storage_bucket is not None:
                remote_url = self._firebase_service.upload_snapshot(
                    f"snapshots/unrecognized/{filename}", jpeg_bytes
                )
                if remote_url:
                    return remote_url

            snap_dir = Path(self._settings.snapshot_local_dir)
            snap_dir.mkdir(parents=True, exist_ok=True)
            file_path = snap_dir / filename
            file_path.write_bytes(jpeg_bytes)
            return f"/api/detections/snapshots/{filename}"
        except Exception as exc:
            logger.warning("Snapshot capture failed: %s", exc)
            return None

    def process_frame(
        self,
        camera_id: str,
        frame_base64: str,
        frame_index: int = 0,
        force_recognize: bool = False,
        detect_objects: bool = True,
        object_backend: Optional[str] = None,
        object_labels: Optional[List[str]] = None,
        detect_danger_zones: bool = True,
    ) -> ProcessFrameResponse:
        """Process a single incoming camera frame through detection, embedding, matching, and routing."""
        started = time.perf_counter()
        camera = self._camera_repo.get_by_id(camera_id)
        if not camera:
            raise KeyError(f"Camera '{camera_id}' not found.")

        frame = decode_base64_image(frame_base64)
        frame_h, frame_w = frame.shape[:2]
        tuning = self._runtime_tuning()

        # Frame skip optimization
        frame_skip = tuning["frame_skip"]
        if not force_recognize and frame_skip > 0 and (frame_index % (frame_skip + 1)) != 0:
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            return ProcessFrameResponse(
                camera_id=camera_id,
                camera_name=str(camera.get("name", "Camera")),
                processed=False,
                skipped_reason=f"Skipped by FRAME_SKIP={frame_skip}",
                frame_width=frame_w,
                frame_height=frame_h,
                faces_detected=0,
                results=[],
                processing_ms=round(elapsed_ms, 2),
            )

        # Optional general object detection (throttled cleanly for CPU responsiveness)
        object_results: List[ObjectDetectionResult] = []
        if detect_objects:
            now_obj = time.monotonic()
            should_detect_objects = force_recognize
            if not should_detect_objects:
                with self._lock:
                    last_obj_ts = self._last_object_ts.get(camera_id, 0.0)
                    if (now_obj - last_obj_ts) >= self._settings.object_detection_interval:
                        self._last_object_ts[camera_id] = now_obj
                        should_detect_objects = True
            if should_detect_objects:
                raw_objects = self._object_detection_service.detect_objects(
                    frame,
                    labels=object_labels,
                    backend_override=object_backend,
                )
                object_results = [
                    ObjectDetectionResult(
                        label=obj.label,
                        confidence=obj.confidence,
                        bbox=BoundingBox(
                            x=obj.bbox[0],
                            y=obj.bbox[1],
                            width=obj.bbox[2],
                            height=obj.bbox[3],
                        ),
                    )
                    for obj in raw_objects
                ]

        # Danger zone detection (Fire, Manhole Pits, Rivers, Canals, Cyclones, etc.)
        raw_hazards = (
            self._danger_zone_service.detect_hazards(
                frame, use_owlvit=(object_backend == "owlvit")
            )
            if detect_danger_zones
            else []
        )

        # Face detection runs on active frames
        detections = self._detection_service.detect_faces(frame)
        if not detections:
            danger_only = [
                DangerZoneResult(
                    hazard_type=hz.hazard_type,
                    severity=hz.severity,
                    confidence=hz.confidence,
                    bbox=BoundingBox(
                        x=hz.bbox[0], y=hz.bbox[1], width=hz.bbox[2], height=hz.bbox[3]
                    ),
                    person_nearby=False,
                )
                for hz in raw_hazards
            ]
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            return ProcessFrameResponse(
                camera_id=camera_id,
                camera_name=str(camera.get("name", "Camera")),
                processed=True,
                frame_width=frame_w,
                frame_height=frame_h,
                faces_detected=0,
                results=[],
                objects_detected=len(object_results),
                objects=object_results,
                danger_zones_detected=len(danger_only),
                danger_zones=danger_only,
                processing_ms=round(elapsed_ms, 2),
            )

        # Check recognition interval throttling
        now = time.monotonic()
        should_run_recognition = force_recognize
        if not should_run_recognition:
            with self._lock:
                last_ts = self._last_recognition_ts.get(camera_id, 0.0)
                if (now - last_ts) >= tuning["recognition_interval"]:
                    self._last_recognition_ts[camera_id] = now
                    should_run_recognition = True

        results: List[FaceMatchResult] = []
        for det in detections:
            x, y, w, h = det.bbox
            bbox_model = BoundingBox(x=x, y=y, width=w, height=h)

            quality_ok, quality_reason = validate_face_quality(
                frame=frame,
                bbox=det.bbox,
                min_face_size=tuning["min_face_size"],
                min_blur_variance=self._settings.min_blur_variance,
            )

            if not should_run_recognition:
                results.append(
                    FaceMatchResult(
                        bbox=bbox_model,
                        detection_confidence=round(det.confidence, 4),
                        confidence=0.0,
                        match_status=MatchStatus.REVIEW_REQUIRED,
                        label="Detected (throttled)",
                        quality_ok=quality_ok,
                        quality_reason=None if quality_ok else quality_reason,
                    )
                )
                continue

            if not quality_ok:
                results.append(
                    FaceMatchResult(
                        bbox=bbox_model,
                        detection_confidence=round(det.confidence, 4),
                        confidence=0.0,
                        match_status=MatchStatus.REVIEW_REQUIRED,
                        label="Low Quality Frame",
                        quality_ok=False,
                        quality_reason=quality_reason,
                    )
                )
                continue

            try:
                embedding = self._embedding_service.generate_embedding_for_face(
                    frame=frame,
                    raw_detection_row=det.raw_row,
                    bbox=det.bbox,
                )
                decision, person_meta = self._matching_service.match(embedding)
            except Exception as exc:
                logger.warning("Recognition error for face at camera %s: %s", camera_id, exc)
                results.append(
                    FaceMatchResult(
                        bbox=bbox_model,
                        detection_confidence=round(det.confidence, 4),
                        confidence=0.0,
                        match_status=MatchStatus.REVIEW_REQUIRED,
                        label="Pending Verification",
                        quality_ok=True,
                        quality_reason="Recognition temporarily unavailable",
                    )
                )
                continue

            snapshot_url: Optional[str] = None
            if (
                decision.match_status in {MatchStatus.UNRECOGNIZED, MatchStatus.REVIEW_REQUIRED}
                and tuning["save_snapshots"]
            ):
                snapshot_url = self._save_snapshot(frame, det.bbox, camera_id)

            routed = self._routing_service.route_recognition_outcome(
                camera=camera,
                match_status=decision.match_status,
                confidence=decision.confidence,
                person_meta=person_meta,
                snapshot_url=snapshot_url,
            )
            dept = routed.get("department")
            detection_doc = routed["detection"]
            alert_doc = routed.get("alert")

            results.append(
                FaceMatchResult(
                    bbox=bbox_model,
                    detection_confidence=round(det.confidence, 4),
                    person_id=person_meta["id"] if decision.match_status == MatchStatus.MATCHED and person_meta else None,
                    person_name=person_meta["name"] if decision.match_status == MatchStatus.MATCHED and person_meta else None,
                    person_role=person_meta["role"] if decision.match_status == MatchStatus.MATCHED and person_meta else None,
                    department_id=dept["id"] if dept else None,
                    department_code=dept.get("code") if dept else None,
                    department_name=dept.get("name") if dept else None,
                    confidence=decision.confidence,
                    match_status=decision.match_status,
                    label=routed["label"],
                    quality_ok=True,
                    detection_id=detection_doc["id"],
                    alert_id=alert_doc["id"] if alert_doc else None,
                )
            )

        # Check person-to-danger-zone proximity and emit targeted hazard alerts
        danger_results: List[DangerZoneResult] = []
        for hz in raw_hazards:
            nearby_person_meta: Optional[Dict] = None
            person_near = False
            for face_res in results:
                p_box = (
                    face_res.bbox.x,
                    face_res.bbox.y,
                    face_res.bbox.width,
                    face_res.bbox.height,
                )
                near, _ = is_person_near_hazard(
                    p_box,
                    hz.bbox,
                    frame_w,
                    frame_h,
                    proximity_threshold=self._settings.danger_proximity_threshold,
                )
                if near:
                    person_near = True
                    if face_res.person_id:
                        nearby_person_meta = {
                            "id": face_res.person_id,
                            "name": face_res.person_name,
                            "department_id": face_res.department_id,
                        }
                    break

            hazard_alert_id: Optional[str] = None
            if person_near and should_run_recognition:
                snap = (
                    self._save_snapshot(frame, hz.bbox, camera_id)
                    if tuning["save_snapshots"]
                    else None
                )
                alert_doc = self._routing_service.route_danger_zone_alert(
                    camera=camera,
                    hazard_type=hz.hazard_type,
                    severity=hz.severity,
                    confidence=hz.confidence,
                    person_meta=nearby_person_meta,
                    snapshot_url=snap,
                )
                hazard_alert_id = str(alert_doc["id"])

            danger_results.append(
                DangerZoneResult(
                    hazard_type=hz.hazard_type,
                    severity=hz.severity,
                    confidence=hz.confidence,
                    bbox=BoundingBox(
                        x=hz.bbox[0], y=hz.bbox[1], width=hz.bbox[2], height=hz.bbox[3]
                    ),
                    person_nearby=person_near,
                    affected_person_name=(
                        nearby_person_meta["name"]
                        if nearby_person_meta
                        else ("Unrecognized Person" if person_near else None)
                    ),
                    alert_id=hazard_alert_id,
                )
            )

        elapsed_ms = (time.perf_counter() - started) * 1000.0
        return ProcessFrameResponse(
            camera_id=camera_id,
            camera_name=str(camera.get("name", "Camera")),
            processed=True,
            frame_width=frame_w,
            frame_height=frame_h,
            faces_detected=len(detections),
            results=results,
            objects_detected=len(object_results),
            objects=object_results,
            danger_zones_detected=len(danger_results),
            danger_zones=danger_results,
            processing_ms=round(elapsed_ms, 2),
        )


@lru_cache(maxsize=1)
def get_camera_service() -> CameraService:
    return CameraService()
