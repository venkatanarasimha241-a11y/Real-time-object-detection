import React, { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Building2,
  Camera,
  FileDown,
  FileText,
  GraduationCap,
  RefreshCw,
  ScanFace,
  ShieldAlert,
  UserCheck,
  Users,
} from "lucide-react";
import {
  CameraActivityChart,
  DepartmentBarChart,
  HourlyTrendChart,
  RoleDistributionChart,
  StatusDonutChart,
} from "../components/charts/CampusCharts";
import { AppShell } from "../components/layout/AppShell";
import { AlertBanner } from "../components/ui/AlertBanner";
import { Badge, statusBadgeTone } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { DataTable, StatCard } from "../components/ui/DataTable";
import { Input, Select } from "../components/ui/FormControls";
import { Grid, Row, Stack } from "../components/ui/Layout";
import { Typography } from "../components/ui/Typography";
import { useAuth } from "../hooks/useAuth";
import { campusService } from "../services/campusService";
import type {
  AlertPublic,
  CameraPublic,
  DashboardStatistics,
  DashboardSummary,
  DepartmentPublic,
  RecentEventItem,
} from "../types/api";
import { formatConfidence, formatStatusLabel, formatTimestamp } from "../utils/formatters";

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [events, setEvents] = useState<RecentEventItem[]>([]);
  const [stats, setStats] = useState<DashboardStatistics | null>(null);
  const [alerts, setAlerts] = useState<AlertPublic[]>([]);
  const [departments, setDepartments] = useState<DepartmentPublic[]>([]);
  const [cameras, setCameras] = useState<CameraPublic[]>([]);
  const [deptFilter, setDeptFilter] = useState("");
  const [cameraFilter, setCameraFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [searchFilter, setSearchFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const dashboardExportRef = useRef<HTMLDivElement | null>(null);
  const chartsExportRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    void Promise.all([campusService.getDepartments(), campusService.getCameras()])
      .then(([depts, cams]) => {
        setDepartments(depts);
        setCameras(cams);
      })
      .catch(() => undefined);
  }, []);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    const activeFilters = {
      departmentId: deptFilter || undefined,
      cameraId: cameraFilter || undefined,
      status: statusFilter || undefined,
      dateFrom: dateFrom || undefined,
      dateTo: dateTo || undefined,
      search: searchFilter || undefined,
    };
    try {
      const [sumRes, evRes, statRes, alertRes] = await Promise.all([
        campusService.getDashboardSummary(activeFilters),
        campusService.getRecentEvents(activeFilters, 12),
        campusService.getStatistics(activeFilters),
        campusService.getAlerts({
          status: "PENDING",
          departmentId: deptFilter || undefined,
          cameraId: cameraFilter || undefined,
          limit: 5,
        }),
      ]);
      setSummary(sumRes);
      setEvents(evRes);
      setStats(statRes);
      setAlerts(alertRes.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard.");
    } finally {
      setLoading(false);
    }
  }, [deptFilter, cameraFilter, statusFilter, dateFrom, dateTo, searchFilter]);

  const resetFilters = () => {
    setDeptFilter("");
    setCameraFilter("");
    setStatusFilter("");
    setDateFrom("");
    setDateTo("");
    setSearchFilter("");
  };

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const title =
    user?.role === "DEPARTMENT_ADMIN" && summary?.department_code
      ? `${summary.department_code} Department Dashboard`
      : user?.role === "SECURITY_OFFICER"
      ? "Security Operations Overview"
      : "Campus Monitoring Dashboard";

  const handleExportPdf = async () => {
    if (!dashboardExportRef.current) return;
    setExporting(true);
    setError(null);
    try {
      const { exportDashboardToPdf } = await import("../utils/dashboardExport");
      await exportDashboardToPdf(dashboardExportRef.current);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to export PDF.");
    } finally {
      setExporting(false);
    }
  };

  const handleExportDoc = async () => {
    setExporting(true);
    setError(null);
    try {
      const { exportDashboardToDoc } = await import("../utils/dashboardExport");
      await exportDashboardToDoc({
        title,
        summary,
        stats,
        events,
        alerts,
        chartsContainer: chartsExportRef.current,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to export Word Doc.");
    } finally {
      setExporting(false);
    }
  };

  return (
    <AppShell
      title={title}
      subtitle={
        summary?.department_name
          ? `Scoped view for ${summary.department_name}`
          : "Real-time campus identity verification and department security telemetry"
      }
    >
      {error && <AlertBanner tone="danger" message={error} />}

      <Row between>
        <Row gap={2}>
          <Button variant="primary" onClick={() => navigate("/cameras")}>
            <Camera size={16} />
            Open Live Camera Monitor
          </Button>
          {user?.role !== "SECURITY_OFFICER" && (
            <Button variant="secondary" onClick={() => navigate("/persons/register")}>
              Register Student / Faculty
            </Button>
          )}
          <Button variant="secondary" onClick={() => navigate("/alerts")}>
            Review Alerts ({summary?.pending_alerts_count ?? 0})
          </Button>
          <Button
            variant="secondary"
            disabled={exporting || loading}
            onClick={() => void handleExportDoc()}
          >
            <FileText size={16} />
            Export to Doc
          </Button>
          <Button
            variant="secondary"
            disabled={exporting || loading}
            onClick={() => void handleExportPdf()}
          >
            <FileDown size={16} />
            Export PDF
          </Button>
        </Row>
        <Button variant="ghost" size="sm" onClick={() => void loadDashboard()} disabled={loading}>
          <RefreshCw size={15} />
          {loading ? "Refreshing..." : "Refresh"}
        </Button>
      </Row>

      <Card padding="md">
        <Stack gap={3}>
          <Row between>
            <Typography variant="h3" tone="primary">
              Advanced Analytics Filters
            </Typography>
            <Button variant="ghost" size="sm" onClick={resetFilters}>
              Reset Filters
            </Button>
          </Row>
          <Grid columns={3}>
            <Select
              label="Department"
              name="dashDept"
              value={deptFilter}
              onChange={setDeptFilter}
              options={[
                { value: "", label: "All Authorized Departments" },
                ...departments.map((d) => ({ value: d.id, label: `${d.code} — ${d.name}` })),
              ]}
            />
            <Select
              label="Camera"
              name="dashCam"
              value={cameraFilter}
              onChange={setCameraFilter}
              options={[
                { value: "", label: "All Cameras" },
                ...cameras.map((c) => ({ value: c.id, label: c.name })),
              ]}
            />
            <Select
              label="Verification Status"
              name="dashStatus"
              value={statusFilter}
              onChange={setStatusFilter}
              options={[
                { value: "", label: "All Outcomes" },
                { value: "MATCHED", label: "Verified Match" },
                { value: "REVIEW_REQUIRED", label: "Pending Verification" },
                { value: "UNRECOGNIZED", label: "Unrecognized" },
              ]}
            />
            <Input
              label="Date From"
              name="dashFrom"
              type="date"
              value={dateFrom}
              onChange={setDateFrom}
            />
            <Input
              label="Date To"
              name="dashTo"
              type="date"
              value={dateTo}
              onChange={setDateTo}
            />
            <Input
              label="Search Person / Camera"
              name="dashSearch"
              placeholder="Name, camera, dept..."
              value={searchFilter}
              onChange={setSearchFilter}
            />
          </Grid>
        </Stack>
      </Card>

      <div ref={dashboardExportRef} className="stack gap-6">
        <Grid columns={4}>
        <StatCard
          label="Students Enrolled"
          value={summary?.students_count ?? 0}
          accent="blue"
          icon={<GraduationCap size={18} />}
        />
        <StatCard
          label="Faculty Enrolled"
          value={summary?.faculty_count ?? 0}
          accent="indigo"
          icon={<Users size={18} />}
        />
        <StatCard
          label="Departments"
          value={summary?.departments_count ?? 0}
          accent="violet"
          icon={<Building2 size={18} />}
        />
        <StatCard
          label="Active Cameras"
          value={summary?.active_cameras_count ?? 0}
          accent="sky"
          icon={<Camera size={18} />}
        />
        <StatCard
          label="Today's Detections"
          value={summary?.todays_detections_count ?? 0}
          accent="teal"
          icon={<ScanFace size={18} />}
        />
        <StatCard
          label="Recognized Today"
          value={summary?.recognized_today_count ?? 0}
          accent="emerald"
          icon={<UserCheck size={18} />}
        />
        <StatCard
          label="Unrecognized Today"
          value={summary?.unrecognized_today_count ?? 0}
          accent="amber"
          icon={<ShieldAlert size={18} />}
        />
        <StatCard
          label="Pending Alerts"
          value={summary?.pending_alerts_count ?? 0}
          hint="Awaiting human review"
          accent="rose"
          icon={<ShieldAlert size={18} />}
        />
      </Grid>

      {stats && (
        <div ref={chartsExportRef} className="stack gap-4">
          <Grid columns={2}>
            <DepartmentBarChart data={stats.by_department} />
            <HourlyTrendChart data={stats.hourly_trend} />
          </Grid>
          <Grid columns={3}>
            <StatusDonutChart breakdown={stats.status_breakdown} />
            <CameraActivityChart data={stats.by_camera} />
            <RoleDistributionChart byRole={stats.by_role} />
          </Grid>
        </div>
      )}

      <Grid columns="main-aside">
        <Card padding="md">
          <Stack gap={3}>
            <Row between>
              <Typography variant="h3" tone="primary">
                Recent Detection Events
              </Typography>
              <Button variant="ghost" size="sm" onClick={() => navigate("/detections")}>
                View All
              </Button>
            </Row>
            <DataTable
              rows={events}
              rowKey={(row) => row.id}
              emptyMessage="No detection events recorded yet."
              columns={[
                {
                  key: "name",
                  header: "Name",
                  render: (row) => (
                    <Typography variant="body" tone="primary">
                      {row.name}
                    </Typography>
                  ),
                },
                {
                  key: "role",
                  header: "Role",
                  render: (row) => (
                    <Typography variant="caption" tone="secondary">
                      {row.role}
                    </Typography>
                  ),
                },
                {
                  key: "dept",
                  header: "Department",
                  render: (row) => <Badge tone="neutral">{row.department}</Badge>,
                },
                {
                  key: "camera",
                  header: "Camera",
                  render: (row) => (
                    <Typography variant="caption" tone="secondary">
                      {row.camera}
                    </Typography>
                  ),
                },
                {
                  key: "time",
                  header: "Time",
                  render: (row) => (
                    <Typography variant="mono" tone="muted">
                      {formatTimestamp(row.time)}
                    </Typography>
                  ),
                },
                {
                  key: "conf",
                  header: "Confidence",
                  render: (row) => (
                    <Typography variant="mono" tone="primary">
                      {formatConfidence(row.confidence)}
                    </Typography>
                  ),
                },
                {
                  key: "status",
                  header: "Status",
                  render: (row) => (
                    <Badge tone={statusBadgeTone(row.status)}>
                      {formatStatusLabel(row.status)}
                    </Badge>
                  ),
                },
              ]}
            />
          </Stack>
        </Card>

        <Card padding="md">
          <Stack gap={3}>
            <Row between>
              <Typography variant="h3" tone="primary">
                Pending Verification Alerts
              </Typography>
              <Button variant="ghost" size="sm" onClick={() => navigate("/alerts")}>
                Triage Queue
              </Button>
            </Row>

            {alerts.length === 0 ? (
              <Card subtle padding="md">
                <Typography variant="body" tone="muted">
                  No pending security alerts. All gates clear.
                </Typography>
              </Card>
            ) : (
              <Stack gap={3}>
                {alerts.map((alert) => (
                  <Card key={alert.id} subtle padding="sm">
                    <Stack gap={2}>
                      <Row between>
                        <Badge tone={statusBadgeTone(alert.status)}>{alert.label}</Badge>
                        <Typography variant="mono" tone="muted">
                          {formatTimestamp(alert.timestamp)}
                        </Typography>
                      </Row>
                      <Typography variant="body" tone="primary">
                        Camera: {alert.camera_name}
                      </Typography>
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => navigate("/alerts")}
                      >
                        Review Event
                      </Button>
                    </Stack>
                  </Card>
                ))}
              </Stack>
            )}
          </Stack>
        </Card>
      </Grid>
      </div>
    </AppShell>
  );
};
