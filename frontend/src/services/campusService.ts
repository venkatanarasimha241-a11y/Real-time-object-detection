import type {
  AlertListResponse,
  AlertPublic,
  AlertStatus,
  AuditLogEntry,
  CameraCreatePayload,
  CameraPublic,
  DashboardStatistics,
  DashboardSummary,
  DepartmentPublic,
  DetectionListResponse,
  HealthResponse,
  NotificationPublic,
  PersonCreatePayload,
  PersonListResponse,
  PersonRegisterResponse,
  ProcessFrameResponse,
  PushConfigResponse,
  RecentEventItem,
  SystemSettingsPublic,
} from "../types/api";
import { apiRequest, getStoredToken } from "./httpClient";

export interface AnalyticsFilterParams {
  departmentId?: string;
  cameraId?: string;
  status?: string;
  dateFrom?: string;
  dateTo?: string;
  search?: string;
}

function buildFilterQuery(filters?: AnalyticsFilterParams, extra?: Record<string, string | number | undefined>): string {
  const params = new URLSearchParams();
  if (filters?.departmentId) params.set("department_id", filters.departmentId);
  if (filters?.cameraId) params.set("camera_id", filters.cameraId);
  if (filters?.status) params.set("status", filters.status);
  if (filters?.dateFrom) params.set("date_from", filters.dateFrom);
  if (filters?.dateTo) params.set("date_to", filters.dateTo);
  if (filters?.search) params.set("search", filters.search);
  if (extra) {
    for (const [k, v] of Object.entries(extra)) {
      if (v !== undefined && v !== "") params.set(k, String(v));
    }
  }
  const str = params.toString();
  return str ? `?${str}` : "";
}

export const campusService = {
  async getHealth(): Promise<HealthResponse> {
    return apiRequest<HealthResponse>("/health");
  },

  async getDashboardSummary(filters?: AnalyticsFilterParams | string): Promise<DashboardSummary> {
    const resolved = typeof filters === "string" ? { departmentId: filters } : filters;
    return apiRequest<DashboardSummary>(`/api/dashboard/summary${buildFilterQuery(resolved)}`);
  },

  async getRecentEvents(
    filters?: AnalyticsFilterParams | string,
    limit = 15
  ): Promise<RecentEventItem[]> {
    const resolved = typeof filters === "string" ? { departmentId: filters } : filters;
    return apiRequest<RecentEventItem[]>(
      `/api/dashboard/recent-events${buildFilterQuery(resolved, { limit })}`
    );
  },

  async getStatistics(filters?: AnalyticsFilterParams | string): Promise<DashboardStatistics> {
    const resolved = typeof filters === "string" ? { departmentId: filters } : filters;
    return apiRequest<DashboardStatistics>(
      `/api/dashboard/statistics${buildFilterQuery(resolved)}`
    );
  },

  async getDepartments(): Promise<DepartmentPublic[]> {
    return apiRequest<DepartmentPublic[]>("/api/departments");
  },

  async createDepartment(name: string, code: string): Promise<DepartmentPublic> {
    return apiRequest<DepartmentPublic>("/api/departments", {
      method: "POST",
      body: JSON.stringify({ name, code, status: "ACTIVE" }),
    });
  },

  async getCameras(): Promise<CameraPublic[]> {
    return apiRequest<CameraPublic[]>("/api/cameras");
  },

  async createCamera(payload: CameraCreatePayload): Promise<CameraPublic> {
    return apiRequest<CameraPublic>("/api/cameras", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async getPersons(params?: {
    departmentId?: string;
    role?: string;
    search?: string;
    limit?: number;
    offset?: number;
  }): Promise<PersonListResponse> {
    const qs = new URLSearchParams();
    if (params?.departmentId) qs.set("department_id", params.departmentId);
    if (params?.role) qs.set("role", params.role);
    if (params?.search) qs.set("search", params.search);
    if (params?.limit) qs.set("limit", String(params.limit));
    if (params?.offset) qs.set("offset", String(params.offset));
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest<PersonListResponse>(`/api/persons${suffix}`);
  },

  async registerPerson(payload: PersonCreatePayload): Promise<PersonRegisterResponse> {
    return apiRequest<PersonRegisterResponse>("/api/persons", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async deletePerson(personId: string): Promise<{ message: string }> {
    return apiRequest<{ message: string }>(`/api/persons/${encodeURIComponent(personId)}`, {
      method: "DELETE",
    });
  },

  async processCameraFrame(payload: {
    cameraId: string;
    frameBase64: string;
    frameIndex: number;
    forceRecognize?: boolean;
    detectObjects?: boolean;
    objectBackend?: "yolo" | "owlvit";
    objectLabels?: string[];
    detectDangerZones?: boolean;
  }): Promise<ProcessFrameResponse> {
    return apiRequest<ProcessFrameResponse>("/api/detections/process", {
      method: "POST",
      body: JSON.stringify({
        camera_id: payload.cameraId,
        frame_base64: payload.frameBase64,
        frame_index: payload.frameIndex,
        force_recognize: payload.forceRecognize ?? false,
        detect_objects: payload.detectObjects ?? true,
        object_backend: payload.objectBackend,
        object_labels: payload.objectLabels,
        detect_danger_zones: payload.detectDangerZones ?? true,
      }),
    });
  },

  async getDetections(params?: {
    departmentId?: string;
    cameraId?: string;
    status?: string;
    role?: string;
    dateFrom?: string;
    dateTo?: string;
    search?: string;
    limit?: number;
    offset?: number;
  }): Promise<DetectionListResponse> {
    const qs = buildFilterQuery(params, {
      role: params?.role,
      limit: params?.limit,
      offset: params?.offset,
    });
    return apiRequest<DetectionListResponse>(`/api/detections${qs}`);
  },

  async downloadDetectionsSheets(params?: {
    departmentId?: string;
    cameraId?: string;
    status?: string;
    role?: string;
    dateFrom?: string;
    dateTo?: string;
    search?: string;
  }): Promise<void> {
    const qs = buildFilterQuery(params, { role: params?.role });
    const baseUrl = (import.meta.env.VITE_API_BASE_URL as string | undefined) || "";
    const token = getStoredToken();
    const response = await fetch(`${baseUrl}/api/detections/export/sheets${qs}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
    if (!response.ok) {
      throw new Error(`Export Sheets failed (${response.status})`);
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "campus-detections.xlsx";
    link.click();
    URL.revokeObjectURL(url);
  },

  async getAlerts(params?: {
    status?: string;
    type?: string;
    cameraId?: string;
    departmentId?: string;
    dateFrom?: string;
    dateTo?: string;
    search?: string;
    limit?: number;
  }): Promise<AlertListResponse> {
    const qs = buildFilterQuery(params, {
      type: params?.type,
      limit: params?.limit,
    });
    return apiRequest<AlertListResponse>(`/api/alerts${qs}`);
  },

  async reviewAlert(
    alertId: string,
    status: AlertStatus,
    notes?: string
  ): Promise<AlertPublic> {
    return apiRequest<AlertPublic>(`/api/alerts/${encodeURIComponent(alertId)}`, {
      method: "PATCH",
      body: JSON.stringify({ status, notes }),
    });
  },

  async resolveAlert(alertId: string, notes?: string): Promise<AlertPublic> {
    return apiRequest<AlertPublic>(`/api/alerts/${encodeURIComponent(alertId)}/resolve`, {
      method: "POST",
      body: JSON.stringify({ notes }),
    });
  },

  async getNotifications(limit = 15): Promise<NotificationPublic[]> {
    return apiRequest<NotificationPublic[]>(`/api/notifications?limit=${limit}`);
  },

  async getPushConfig(): Promise<PushConfigResponse> {
    return apiRequest<PushConfigResponse>("/api/notifications/push-config");
  },

  async subscribeWebPush(payload: {
    endpoint: string;
    keys?: Record<string, string>;
    fcm_token?: string;
  }): Promise<{ status: string; user_id: string }> {
    return apiRequest<{ status: string; user_id: string }>("/api/notifications/subscribe", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async getAuditLogs(limit = 50): Promise<AuditLogEntry[]> {
    return apiRequest<AuditLogEntry[]>(`/api/audit-logs?limit=${limit}`);
  },

  async markNotificationRead(id: string): Promise<NotificationPublic> {
    return apiRequest<NotificationPublic>(`/api/notifications/${encodeURIComponent(id)}/read`, {
      method: "PATCH",
    });
  },

  async sendTestNotification(): Promise<NotificationPublic> {
    return apiRequest<NotificationPublic>("/api/notifications/test", {
      method: "POST",
    });
  },

  async markAllNotificationsRead(): Promise<{ marked_read: number }> {
    return apiRequest<{ marked_read: number }>("/api/notifications/read-all", {
      method: "POST",
    });
  },

  async getSettings(): Promise<SystemSettingsPublic> {
    return apiRequest<SystemSettingsPublic>("/api/settings");
  },

  async updateSettings(
    patch: Partial<SystemSettingsPublic>
  ): Promise<SystemSettingsPublic> {
    return apiRequest<SystemSettingsPublic>("/api/settings", {
      method: "PUT",
      body: JSON.stringify(patch),
    });
  },
};
