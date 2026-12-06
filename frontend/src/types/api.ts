export type UserRole = "SUPER_ADMIN" | "DEPARTMENT_ADMIN" | "SECURITY_OFFICER";
export type PersonRole = "Student" | "Faculty";
export type PersonStatus = "ACTIVE" | "INACTIVE" | "SUSPENDED";
export type MatchStatus = "MATCHED" | "UNRECOGNIZED" | "REVIEW_REQUIRED";
export type AlertStatus = "PENDING" | "REVIEWED" | "RESOLVED";
export type CameraType = "BROWSER_WEBCAM" | "RTSP" | "HTTP_STREAM";
export type CameraStatus = "ONLINE" | "OFFLINE" | "MAINTENANCE";

export interface UserPublic {
  id: string;
  email: string;
  name: string;
  role: UserRole;
  department_id?: string | null;
  department_code?: string | null;
  status: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: UserPublic;
}

export interface DepartmentPublic {
  id: string;
  name: string;
  code: string;
  status: "ACTIVE" | "INACTIVE";
  created_at: string;
}

export interface PersonPublic {
  id: string;
  college_id: string;
  name: string;
  email?: string | null;
  phone_number?: string | null;
  role: PersonRole;
  department_id: string;
  department_name?: string | null;
  department_code?: string | null;
  status: PersonStatus;
  has_embedding: boolean;
  embedding_samples: number;
  consent_confirmed: boolean;
  created_at: string;
  updated_at: string;
}

export interface PersonListResponse {
  items: PersonPublic[];
  total: number;
  limit: number;
  offset: number;
}

export interface PersonCreatePayload {
  college_id: string;
  name: string;
  email?: string;
  phone_number?: string;
  role: PersonRole;
  department_id: string;
  status: PersonStatus;
  face_images: string[];
  consent_confirmed: boolean;
}

export interface PersonRegisterResponse {
  person: PersonPublic;
  images_accepted: number;
  images_rejected: number;
  quality_notes: string[];
}

export interface CameraPublic {
  id: string;
  name: string;
  location: string;
  type: CameraType;
  stream_url?: string | null;
  department_id?: string | null;
  status: CameraStatus;
  created_at: string;
  updated_at?: string | null;
}

export interface CameraCreatePayload {
  name: string;
  location: string;
  type: CameraType;
  stream_url?: string;
  department_id?: string;
  status: CameraStatus;
}

export interface BoundingBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface FaceMatchResult {
  bbox: BoundingBox;
  detection_confidence: number;
  person_id?: string | null;
  person_name?: string | null;
  person_role?: string | null;
  department_id?: string | null;
  department_code?: string | null;
  department_name?: string | null;
  confidence: number;
  match_status: MatchStatus;
  label: string;
  quality_ok: boolean;
  quality_reason?: string | null;
  detection_id?: string | null;
  alert_id?: string | null;
}

export interface ObjectDetectionResult {
  label: string;
  confidence: number;
  bbox: BoundingBox;
}

export interface DangerZoneResult {
  hazard_type: string;
  severity: string;
  confidence: number;
  bbox: BoundingBox;
  person_nearby: boolean;
  affected_person_name?: string | null;
  alert_id?: string | null;
}

export interface ProcessFrameResponse {
  camera_id: string;
  camera_name: string;
  processed: boolean;
  skipped_reason?: string | null;
  frame_width: number;
  frame_height: number;
  faces_detected: number;
  results: FaceMatchResult[];
  objects_detected: number;
  objects: ObjectDetectionResult[];
  danger_zones_detected: number;
  danger_zones: DangerZoneResult[];
  processing_ms: number;
}

export interface DetectionPublic {
  id: string;
  person_id?: string | null;
  person_name: string;
  person_role?: string | null;
  camera_id: string;
  camera_name: string;
  department_id?: string | null;
  department_code?: string | null;
  department_name?: string | null;
  timestamp: string;
  confidence: number;
  status: MatchStatus;
  snapshot_url?: string | null;
}

export interface DetectionListResponse {
  items: DetectionPublic[];
  total: number;
  limit: number;
  offset: number;
}

export interface AlertPublic {
  id: string;
  camera_id: string;
  camera_name: string;
  detection_id?: string | null;
  timestamp: string;
  type: "UNRECOGNIZED_PERSON" | "REVIEW_REQUIRED" | "DANGER_ZONE";
  label: string;
  hazard_type?: string | null;
  affected_person_id?: string | null;
  affected_person_name?: string | null;
  confidence: number;
  snapshot_url?: string | null;
  status: AlertStatus;
  reviewed_by?: string | null;
  reviewed_at?: string | null;
  notes?: string | null;
}

export interface AlertListResponse {
  items: AlertPublic[];
  total: number;
  limit: number;
  offset: number;
}

export interface NotificationPublic {
  id: string;
  department_id?: string | null;
  target_user_id?: string | null;
  target_person_id?: string | null;
  target_role?: string | null;
  category: string;
  severity: string;
  alert_id?: string | null;
  detection_id?: string | null;
  message: string;
  status: "UNREAD" | "READ";
  created_at: string;
}

export interface PushConfigResponse {
  vapid_public_key: string;
  web_push_enabled: boolean;
}

export interface AuditLogEntry {
  timestamp: string;
  actor: string;
  action: string;
  resource_id: string;
  status: string;
}

export interface DashboardSummary {
  students_count: number;
  faculty_count: number;
  departments_count: number;
  active_cameras_count: number;
  todays_detections_count: number;
  recognized_today_count: number;
  unrecognized_today_count: number;
  pending_alerts_count: number;
  department_id?: string | null;
  department_name?: string | null;
  department_code?: string | null;
}

export interface RecentEventItem {
  id: string;
  name: string;
  role: string;
  department: string;
  department_id?: string | null;
  camera: string;
  camera_id: string;
  time: string;
  confidence: number;
  status: string;
}

export interface DepartmentStatItem {
  department_id: string;
  department_code: string;
  department_name: string;
  students_recognized: number;
  faculty_recognized: number;
  unrecognized_events: number;
  total_events: number;
}

export interface HourlyTrendItem {
  hour: string;
  recognized: number;
  unrecognized: number;
  review_required: number;
}

export interface CameraStatItem {
  camera_id: string;
  camera_name: string;
  recognized: number;
  unrecognized: number;
  total: number;
}

export interface DashboardStatistics {
  by_department: DepartmentStatItem[];
  hourly_trend: HourlyTrendItem[];
  by_camera: CameraStatItem[];
  by_role: Record<string, number>;
  status_breakdown: Record<string, number>;
}

export interface SystemSettingsPublic {
  face_match_threshold: number;
  face_review_threshold: number;
  frame_skip: number;
  recognition_interval: number;
  min_face_size: number;
  save_unrecognized_snapshots: boolean;
  data_backend_mode: string;
  updated_at?: string | null;
  updated_by?: string | null;
}

export interface HealthResponse {
  status: string;
  app: string;
  version: string;
  environment: string;
  database: {
    mode: string;
    connected: boolean;
    project_id_configured: boolean;
    storage_configured: boolean;
    detail: string;
  };
  ai_detector_ready: boolean;
}
