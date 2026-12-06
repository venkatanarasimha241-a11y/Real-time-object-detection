"""Live frame detection/recognition and historical detection query endpoints."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse

from backend.config import get_settings
from backend.dependencies import assert_department_access, get_current_user
from backend.models.domain import UserRole
from backend.repositories.camera_repository import CameraRepository
from backend.repositories.detection_repository import DetectionRepository
from backend.schemas.common import (
    DetectionListResponse,
    DetectionPublic,
    ProcessFrameRequest,
    ProcessFrameResponse,
)
from backend.services.camera_service import get_camera_service

router = APIRouter(prefix="/api/detections", tags=["Detections"])


@router.post("/process", response_model=ProcessFrameResponse)
async def process_frame(
    payload: ProcessFrameRequest,
    current_user: Dict = Depends(get_current_user),
) -> ProcessFrameResponse:
    """Process a single browser-webcam or IP-camera frame through the AI pipeline."""
    cam = CameraRepository().get_by_id(payload.camera_id)
    if not cam:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Camera '{payload.camera_id}' not found.",
        )

    if (
        current_user.get("role") == UserRole.DEPARTMENT_ADMIN.value
        and cam.get("department_id") not in {None, current_user.get("department_id")}
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to process frames for another department's camera.",
        )

    try:
        return get_camera_service().process_frame(
            camera_id=payload.camera_id,
            frame_base64=payload.frame_base64,
            frame_index=payload.frame_index,
            force_recognize=payload.force_recognize,
            detect_objects=payload.detect_objects,
            object_backend=payload.object_backend,
            object_labels=payload.object_labels,
            detect_danger_zones=payload.detect_danger_zones,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.get("", response_model=DetectionListResponse)
async def list_detections(
    department_id: Optional[str] = Query(default=None),
    camera_id: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    role: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: Dict = Depends(get_current_user),
) -> DetectionListResponse:
    """List detection events with advanced multi-criteria filtering and department scoping."""
    scoped_dept = assert_department_access(current_user, department_id)
    filters: Dict[str, object] = {}
    if scoped_dept:
        filters["department_id"] = scoped_dept
    if camera_id:
        filters["camera_id"] = camera_id
    if status_filter:
        filters["status"] = status_filter
    if role:
        filters["person_role"] = role

    all_items = DetectionRepository().list_all(
        filters=filters or None,
        order_by="timestamp",
        descending=True,
    )
    filtered = []
    needle = search.strip().lower() if search else None
    for item in all_items:
        ts_date = str(item.get("timestamp", ""))[:10]
        if date_from and ts_date and ts_date < date_from:
            continue
        if date_to and ts_date and ts_date > date_to:
            continue
        if needle:
            haystack = " ".join(
                [
                    str(item.get("person_name", "")),
                    str(item.get("camera_name", "")),
                    str(item.get("department_code", "")),
                ]
            ).lower()
            if needle not in haystack:
                continue
        filtered.append(item)

    total = len(filtered)
    paged = filtered[offset : offset + limit]
    return DetectionListResponse(
        items=[DetectionPublic(**item) for item in paged],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/snapshots/{filename}")
async def get_snapshot(
    filename: str,
    current_user: Dict = Depends(get_current_user),
) -> FileResponse:
    """Serve a locally stored unrecognized snapshot crop securely."""
    _ = current_user
    safe_name = Path(filename).name
    if safe_name != filename or not safe_name.lower().endswith(".jpg"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid snapshot name.")
    snap_path = Path(get_settings().snapshot_local_dir) / safe_name
    if not snap_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Snapshot not found.")
    return FileResponse(path=str(snap_path), media_type="image/jpeg")


@router.get("/{detection_id}", response_model=DetectionPublic)
async def get_detection(
    detection_id: str,
    current_user: Dict = Depends(get_current_user),
) -> DetectionPublic:
    """Fetch a single detection event."""
    item = DetectionRepository().get_by_id(detection_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Detection not found.")
    assert_department_access(current_user, item.get("department_id"))
    return DetectionPublic(**item)
