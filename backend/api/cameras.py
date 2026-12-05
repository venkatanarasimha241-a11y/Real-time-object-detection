"""Camera management APIs supporting browser webcams and future IP/RTSP streams."""

from __future__ import annotations

from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, status

from backend.dependencies import get_current_user, require_roles
from backend.models.domain import UserRole
from backend.repositories.camera_repository import CameraRepository
from backend.repositories.department_repository import DepartmentRepository
from backend.schemas.common import CameraCreate, CameraPublic, CameraUpdate
from backend.utils.logger import emit_audit_event

router = APIRouter(prefix="/api/cameras", tags=["Cameras"])


@router.post("", response_model=CameraPublic, status_code=status.HTTP_201_CREATED)
async def create_camera(
    payload: CameraCreate,
    current_user: Dict = Depends(require_roles(UserRole.SUPER_ADMIN, UserRole.SECURITY_OFFICER)),
) -> CameraPublic:
    """Register a new browser webcam or future RTSP/HTTP IP camera."""
    if payload.department_id and not DepartmentRepository().get_by_id(payload.department_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")

    cam_repo = CameraRepository()
    clean_name = payload.name.strip()
    clean_loc = payload.location.strip()
    for existing in cam_repo.list_all(order_by=None):
        if (
            str(existing.get("name", "")).strip().lower() == clean_name.lower()
            and str(existing.get("location", "")).strip().lower() == clean_loc.lower()
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Camera '{clean_name}' at '{clean_loc}' is already registered.",
            )

    created = cam_repo.create(
        {
            "name": clean_name,
            "location": clean_loc,
            "type": payload.type.value,
            "stream_url": payload.stream_url.strip() if payload.stream_url else None,
            "department_id": payload.department_id,
            "status": payload.status.value,
        }
    )
    emit_audit_event(
        actor=str(current_user["id"]),
        action="CAMERA_CREATE",
        resource_id=str(created["id"]),
        status="SUCCESS",
    )
    return CameraPublic(**created)


@router.get("", response_model=List[CameraPublic])
async def list_cameras(
    current_user: Dict = Depends(get_current_user),
) -> List[CameraPublic]:
    """List registered cameras."""
    cameras = CameraRepository().list_all(order_by="created_at", descending=False)
    if current_user.get("role") == UserRole.DEPARTMENT_ADMIN.value:
        dept_id = current_user.get("department_id")
        cameras = [
            c for c in cameras if c.get("department_id") in {None, dept_id}
        ]
    return [CameraPublic(**c) for c in cameras]


@router.get("/{camera_id}", response_model=CameraPublic)
async def get_camera(
    camera_id: str,
    current_user: Dict = Depends(get_current_user),
) -> CameraPublic:
    """Get camera details by ID."""
    cam = CameraRepository().get_by_id(camera_id)
    if not cam:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found.")
    if (
        current_user.get("role") == UserRole.DEPARTMENT_ADMIN.value
        and cam.get("department_id") not in {None, current_user.get("department_id")}
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return CameraPublic(**cam)


@router.put("/{camera_id}", response_model=CameraPublic)
async def update_camera(
    camera_id: str,
    payload: CameraUpdate,
    current_user: Dict = Depends(require_roles(UserRole.SUPER_ADMIN, UserRole.SECURITY_OFFICER)),
) -> CameraPublic:
    """Update camera metadata, stream URL, or status."""
    patch: Dict[str, object] = {}
    if payload.name is not None:
        patch["name"] = payload.name.strip()
    if payload.location is not None:
        patch["location"] = payload.location.strip()
    if payload.type is not None:
        patch["type"] = payload.type.value
    if payload.stream_url is not None:
        patch["stream_url"] = payload.stream_url.strip() or None
    if payload.department_id is not None:
        if payload.department_id and not DepartmentRepository().get_by_id(payload.department_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")
        patch["department_id"] = payload.department_id or None
    if payload.status is not None:
        patch["status"] = payload.status.value

    updated = CameraRepository().update(camera_id, patch)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Camera not found.")

    emit_audit_event(
        actor=str(current_user["id"]),
        action="CAMERA_UPDATE",
        resource_id=camera_id,
        status="SUCCESS",
    )
    return CameraPublic(**updated)
