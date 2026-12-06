"""Department, Camera, Detection, Alert, Notification, Dashboard, and Settings schemas."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from backend.models.domain import (
    AlertStatus,
    AlertType,
    CameraStatus,
    CameraType,
    DepartmentStatus,
    MatchStatus,
    NotificationStatus,
)


class DepartmentCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    code: str = Field(..., min_length=2, max_length=16)
    status: DepartmentStatus = DepartmentStatus.ACTIVE


class DepartmentPublic(BaseModel):
    id: str
    name: str
    code: str
    status: DepartmentStatus
    created_at: str


class CameraCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    location: str = Field(..., min_length=2, max_length=160)
    type: CameraType = CameraType.BROWSER_WEBCAM
    stream_url: Optional[str] = Field(default=None, max_length=512)
    department_id: Optional[str] = Field(default=None, max_length=64)
    status: CameraStatus = CameraStatus.ONLINE


class CameraUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    location: Optional[str] = Field(default=None, min_length=2, max_length=160)
    type: Optional[CameraType] = None
    stream_url: Optional[str] = Field(default=None, max_length=512)
    department_id: Optional[str] = Field(default=None, max_length=64)
    status: Optional[CameraStatus] = None


class CameraPublic(BaseModel):
    id: str
    name: str
    location: str
    type: CameraType
    stream_url: Optional[str] = None
    department_id: Optional[str] = None
    status: CameraStatus
    created_at: str
    updated_at: Optional[str] = None


class ProcessFrameRequest(BaseModel):
    camera_id: str = Field(..., min_length=1, max_length=64)
    frame_base64: str = Field(..., min_length=16)
    frame_index: int = Field(default=0, ge=0)
    force_recognize: bool = Field(default=False)
    detect_objects: bool = Field(default=True)
    object_backend: Optional[str] = Field(default=None, pattern="^(yolo|owlvit)$")
    object_labels: Optional[List[str]] = Field(default=None, max_length=30)
    detect_danger_zones: bool = Field(default=True)


class BoundingBox(BaseModel):
    x: int
    y: int
    width: int
    height: int


class ObjectDetectionResult(BaseModel):
    label: str
    confidence: float
    bbox: BoundingBox


class DangerZoneResult(BaseModel):
    hazard_type: str
    severity: str
    confidence: float
    bbox: BoundingBox
    person_nearby: bool = False
    affected_person_name: Optional[str] = None
    alert_id: Optional[str] = None


class FaceMatchResult(BaseModel):
    bbox: BoundingBox
    detection_confidence: float
    person_id: Optional[str] = None
    person_name: Optional[str] = None
    person_role: Optional[str] = None
    department_id: Optional[str] = None
    department_code: Optional[str] = None
    department_name: Optional[str] = None
    confidence: float
    match_status: MatchStatus
    label: str
    quality_ok: bool = True
    quality_reason: Optional[str] = None
    detection_id: Optional[str] = None
    alert_id: Optional[str] = None


class ProcessFrameResponse(BaseModel):
    camera_id: str
    camera_name: str
    processed: bool
    skipped_reason: Optional[str] = None
    frame_width: int
    frame_height: int
    faces_detected: int
    results: List[FaceMatchResult] = Field(default_factory=list)
    objects_detected: int = 0
    objects: List[ObjectDetectionResult] = Field(default_factory=list)
    danger_zones_detected: int = 0
    danger_zones: List[DangerZoneResult] = Field(default_factory=list)
    processing_ms: float


class DetectionPublic(BaseModel):
    id: str
    person_id: Optional[str] = None
    person_name: str
    person_role: Optional[str] = None
    camera_id: str
    camera_name: str
    department_id: Optional[str] = None
    department_code: Optional[str] = None
    department_name: Optional[str] = None
    timestamp: str
    confidence: float
    status: MatchStatus
    snapshot_url: Optional[str] = None


class DetectionListResponse(BaseModel):
    items: List[DetectionPublic]
    total: int
    limit: int
    offset: int


class AlertPublic(BaseModel):
    id: str
    camera_id: str
    camera_name: str
    detection_id: Optional[str] = None
    timestamp: str
    type: AlertType
    label: str
    hazard_type: Optional[str] = None
    affected_person_id: Optional[str] = None
    affected_person_name: Optional[str] = None
    confidence: float
    snapshot_url: Optional[str] = None
    status: AlertStatus
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[str] = None
    notes: Optional[str] = None


class AlertListResponse(BaseModel):
    items: List[AlertPublic]
    total: int
    limit: int
    offset: int


class AlertReviewRequest(BaseModel):
    status: AlertStatus = AlertStatus.REVIEWED
    notes: Optional[str] = Field(default=None, max_length=500)


class AlertResolveRequest(BaseModel):
    notes: Optional[str] = Field(default=None, max_length=500)


class NotificationPublic(BaseModel):
    id: str
    department_id: Optional[str] = None
    target_user_id: Optional[str] = None
    target_person_id: Optional[str] = None
    target_role: Optional[str] = None
    category: str = "IDENTITY"
    severity: str = "INFO"
    alert_id: Optional[str] = None
    detection_id: Optional[str] = None
    message: str
    status: NotificationStatus
    created_at: str


class PushSubscriptionRequest(BaseModel):
    endpoint: str = Field(..., min_length=8, max_length=1024)
    keys: Optional[Dict[str, str]] = None
    fcm_token: Optional[str] = Field(default=None, max_length=512)


class PushConfigResponse(BaseModel):
    vapid_public_key: str
    web_push_enabled: bool


class DashboardSummary(BaseModel):
    students_count: int
    faculty_count: int
    departments_count: int
    active_cameras_count: int
    todays_detections_count: int
    recognized_today_count: int
    unrecognized_today_count: int
    pending_alerts_count: int
    department_id: Optional[str] = None
    department_name: Optional[str] = None
    department_code: Optional[str] = None


class RecentEventItem(BaseModel):
    id: str
    name: str
    role: str
    department: str
    department_id: Optional[str] = None
    camera: str
    camera_id: str
    time: str
    confidence: float
    status: str


class DepartmentStatItem(BaseModel):
    department_id: str
    department_code: str
    department_name: str
    students_recognized: int
    faculty_recognized: int
    unrecognized_events: int
    total_events: int


class HourlyTrendItem(BaseModel):
    hour: str
    recognized: int
    unrecognized: int
    review_required: int


class CameraStatItem(BaseModel):
    camera_id: str
    camera_name: str
    recognized: int
    unrecognized: int
    total: int


class DashboardStatistics(BaseModel):
    by_department: List[DepartmentStatItem]
    hourly_trend: List[HourlyTrendItem]
    by_camera: List[CameraStatItem] = Field(default_factory=list)
    by_role: Dict[str, int] = Field(default_factory=dict)
    status_breakdown: Dict[str, int]


class SystemSettingsPublic(BaseModel):
    face_match_threshold: float
    face_review_threshold: float
    frame_skip: int
    recognition_interval: float
    min_face_size: int
    save_unrecognized_snapshots: bool
    data_backend_mode: str
    updated_at: Optional[str] = None
    updated_by: Optional[str] = None


class SystemSettingsUpdate(BaseModel):
    face_match_threshold: Optional[float] = Field(default=None, ge=0.2, le=0.95)
    face_review_threshold: Optional[float] = Field(default=None, ge=0.1, le=0.9)
    frame_skip: Optional[int] = Field(default=None, ge=0, le=30)
    recognition_interval: Optional[float] = Field(default=None, ge=0.2, le=30.0)
    min_face_size: Optional[int] = Field(default=None, ge=24, le=400)
    save_unrecognized_snapshots: Optional[bool] = None
    extra: Optional[Dict[str, Any]] = None
