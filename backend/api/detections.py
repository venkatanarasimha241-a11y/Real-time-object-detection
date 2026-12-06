"""Live frame detection/recognition and historical detection query endpoints."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse, StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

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


def _query_filtered_detections(
    current_user: Dict,
    department_id: Optional[str] = None,
    camera_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    role: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    search: Optional[str] = None,
) -> List[Dict]:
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
    filtered: List[Dict] = []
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
    return filtered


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
    filtered = _query_filtered_detections(
        current_user=current_user,
        department_id=department_id,
        camera_id=camera_id,
        status_filter=status_filter,
        role=role,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )
    total = len(filtered)
    paged = filtered[offset : offset + limit]
    return DetectionListResponse(
        items=[DetectionPublic(**item) for item in paged],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/export/sheets")
async def export_detections_sheets(
    department_id: Optional[str] = Query(default=None),
    camera_id: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    role: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: Dict = Depends(get_current_user),
) -> StreamingResponse:
    """Export exact filtered detection events as a styled Excel/Google Sheets (.xlsx) workbook."""
    rows = _query_filtered_detections(
        current_user=current_user,
        department_id=department_id,
        camera_id=camera_id,
        status_filter=status_filter,
        role=role,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )

    wb = Workbook()
    ws = wb.active
    ws.title = "Detection Events"
    headers = [
        "Event ID",
        "Timestamp (UTC)",
        "Identity",
        "Role",
        "Department",
        "Camera",
        "Confidence (%)",
        "Status",
    ]
    ws.append(headers)
    header_fill = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font

    for item in rows:
        conf_pct = round(float(item.get("confidence", 0.0)) * 100.0, 2)
        ws.append(
            [
                str(item.get("id", "")),
                str(item.get("timestamp", "")),
                str(item.get("person_name", "Unrecognized")),
                str(item.get("person_role") or "Not Verified"),
                str(item.get("department_code") or "Campus-Wide"),
                str(item.get("camera_name", "")),
                conf_pct,
                str(item.get("status", "")),
            ]
        )

    for col in ws.columns:
        max_len = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(42, max(14, max_len + 3))

    # Summary Sheet with exact counts
    ws_sum = wb.create_sheet("Summary")
    ws_sum.append(["Metric", "Count"])
    for cell in ws_sum[1]:
        cell.fill = header_fill
        cell.font = header_font
    matched = sum(1 for r in rows if r.get("status") == "MATCHED")
    review = sum(1 for r in rows if r.get("status") == "REVIEW_REQUIRED")
    unrec = sum(1 for r in rows if r.get("status") == "UNRECOGNIZED")
    ws_sum.append(["Total Filtered Events", len(rows)])
    ws_sum.append(["Verified Matches (MATCHED)", matched])
    ws_sum.append(["Pending Verification (REVIEW_REQUIRED)", review])
    ws_sum.append(["Unrecognized (UNRECOGNIZED)", unrec])
    ws_sum.column_dimensions["A"].width = 36
    ws_sum.column_dimensions["B"].width = 16

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="campus-detections.xlsx"'},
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
