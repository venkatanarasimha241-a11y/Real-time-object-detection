import React, { useCallback, useEffect, useState } from "react";
import { Download, FileSpreadsheet, RefreshCw } from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { AlertBanner } from "../components/ui/AlertBanner";
import { Badge, statusBadgeTone } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { DataTable } from "../components/ui/DataTable";
import { Input, Select } from "../components/ui/FormControls";
import { Grid, Row, Stack } from "../components/ui/Layout";
import { Typography } from "../components/ui/Typography";
import { campusService } from "../services/campusService";
import type { CameraPublic, DepartmentPublic, DetectionPublic } from "../types/api";
import {
  exportRowsToCsv,
  formatConfidence,
  formatStatusLabel,
  formatTimestamp,
} from "../utils/formatters";

export const DetectionsPage: React.FC = () => {
  const [detections, setDetections] = useState<DetectionPublic[]>([]);
  const [departments, setDepartments] = useState<DepartmentPublic[]>([]);
  const [cameras, setCameras] = useState<CameraPublic[]>([]);
  const [deptFilter, setDeptFilter] = useState("");
  const [cameraFilter, setCameraFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void Promise.all([campusService.getDepartments(), campusService.getCameras()])
      .then(([depts, cams]) => {
        setDepartments(depts);
        setCameras(cams);
      })
      .catch(() => undefined);
  }, []);

  const loadDetections = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await campusService.getDetections({
        departmentId: deptFilter || undefined,
        cameraId: cameraFilter || undefined,
        status: statusFilter || undefined,
        role: roleFilter || undefined,
        dateFrom: dateFrom || undefined,
        dateTo: dateTo || undefined,
        search: search || undefined,
        limit: 100,
      });
      setDetections(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load detections.");
    } finally {
      setLoading(false);
    }
  }, [deptFilter, cameraFilter, statusFilter, roleFilter, dateFrom, dateTo, search]);

  useEffect(() => {
    void loadDetections();
  }, [loadDetections]);

  const resetFilters = () => {
    setDeptFilter("");
    setCameraFilter("");
    setStatusFilter("");
    setRoleFilter("");
    setDateFrom("");
    setDateTo("");
    setSearch("");
  };

  return (
    <AppShell
      title="Detection Events Log"
      subtitle="Audit trail of verified student/faculty detections and unrecognized appearances"
    >
      {error && <AlertBanner tone="danger" message={error} />}

      <Card padding="md">
        <Stack gap={4}>
          <Row between>
            <Typography variant="h3" tone="primary">
              Advanced Detection Filters ({detections.length})
            </Typography>
            <Row gap={2}>
              <Button variant="ghost" size="sm" onClick={resetFilters}>
                Reset
              </Button>
              <Button
                variant="secondary"
                size="sm"
                onClick={() =>
                  exportRowsToCsv(
                    "campus-detections.csv",
                    ["Timestamp", "Identity", "Role", "Department", "Camera", "Confidence", "Status"],
                    detections.map((d) => [
                      d.timestamp,
                      d.person_name,
                      d.person_role ?? "Not Verified",
                      d.department_code ?? "Campus-Wide",
                      d.camera_name,
                      formatConfidence(d.confidence),
                      formatStatusLabel(d.status),
                    ])
                  )
                }
              >
                <Download size={15} />
                Export CSV
              </Button>
              <Button
                variant="primary"
                size="sm"
                onClick={() => {
                  setError(null);
                  void campusService
                    .downloadDetectionsSheets({
                      departmentId: deptFilter || undefined,
                      cameraId: cameraFilter || undefined,
                      status: statusFilter || undefined,
                      role: roleFilter || undefined,
                      dateFrom: dateFrom || undefined,
                      dateTo: dateTo || undefined,
                      search: search || undefined,
                    })
                    .catch((err) => {
                      setError(
                        err instanceof Error ? err.message : "Failed to export Sheets."
                      );
                    });
                }}
              >
                <FileSpreadsheet size={15} />
                Export Sheets
              </Button>
              <Button variant="secondary" onClick={() => void loadDetections()} disabled={loading}>
                <RefreshCw size={15} />
                Refresh
              </Button>
            </Row>
          </Row>

          <Grid columns={4}>
            <Select
              label="Department"
              name="detDept"
              value={deptFilter}
              onChange={setDeptFilter}
              options={[
                { value: "", label: "All Departments" },
                ...departments.map((d) => ({ value: d.id, label: `${d.code} — ${d.name}` })),
              ]}
            />
            <Select
              label="Camera"
              name="detCam"
              value={cameraFilter}
              onChange={setCameraFilter}
              options={[
                { value: "", label: "All Cameras" },
                ...cameras.map((c) => ({ value: c.id, label: c.name })),
              ]}
            />
            <Select
              label="Verification Status"
              name="detectionStatus"
              value={statusFilter}
              onChange={setStatusFilter}
              options={[
                { value: "", label: "All Detection Outcomes" },
                { value: "MATCHED", label: "Verified Match" },
                { value: "REVIEW_REQUIRED", label: "Pending Verification" },
                { value: "UNRECOGNIZED", label: "Unrecognized / Not Verified" },
              ]}
            />
            <Select
              label="Role"
              name="detRole"
              value={roleFilter}
              onChange={setRoleFilter}
              options={[
                { value: "", label: "All Roles" },
                { value: "Student", label: "Student" },
                { value: "Faculty", label: "Faculty" },
              ]}
            />
            <Input
              label="Date From"
              name="detFrom"
              type="date"
              value={dateFrom}
              onChange={setDateFrom}
            />
            <Input
              label="Date To"
              name="detTo"
              type="date"
              value={dateTo}
              onChange={setDateTo}
            />
            <Input
              label="Search Name / Camera"
              name="detSearch"
              placeholder="Search..."
              value={search}
              onChange={setSearch}
            />
          </Grid>

          <DataTable
            rows={detections}
            rowKey={(row) => row.id}
            emptyMessage="No detections match this filter."
            columns={[
              {
                key: "time",
                header: "Timestamp",
                render: (row) => (
                  <Typography variant="mono" tone="muted">
                    {formatTimestamp(row.timestamp)}
                  </Typography>
                ),
              },
              {
                key: "person",
                header: "Identity",
                render: (row) => (
                  <Typography variant="body" tone="primary">
                    {row.person_name}
                  </Typography>
                ),
              },
              {
                key: "role",
                header: "Role",
                render: (row) => (
                  <Typography variant="caption" tone="secondary">
                    {row.person_role ?? "Not Verified"}
                  </Typography>
                ),
              },
              {
                key: "dept",
                header: "Department",
                render: (row) => (
                  <Badge tone="neutral">{row.department_code ?? "Campus-Wide"}</Badge>
                ),
              },
              {
                key: "camera",
                header: "Camera",
                render: (row) => (
                  <Typography variant="caption" tone="secondary">
                    {row.camera_name}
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
    </AppShell>
  );
};
