import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CheckCircle2, Download, Eye, RefreshCw, UserPlus } from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { AlertBanner } from "../components/ui/AlertBanner";
import { Badge, statusBadgeTone } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { DataTable } from "../components/ui/DataTable";
import { Input, Select } from "../components/ui/FormControls";
import { Grid, Row, Stack } from "../components/ui/Layout";
import { SnapshotImage } from "../components/ui/SnapshotImage";
import { Typography } from "../components/ui/Typography";
import { useAuth } from "../hooks/useAuth";
import { campusService } from "../services/campusService";
import type { AlertPublic, CameraPublic } from "../types/api";
import {
  exportRowsToCsv,
  formatConfidence,
  formatStatusLabel,
  formatTimestamp,
} from "../utils/formatters";

export const AlertsPage: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [alerts, setAlerts] = useState<AlertPublic[]>([]);
  const [cameras, setCameras] = useState<CameraPublic[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [cameraFilter, setCameraFilter] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [search, setSearch] = useState("");
  const [reviewNotes, setReviewNotes] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const canModifyAlerts =
    user?.role === "SUPER_ADMIN" || user?.role === "SECURITY_OFFICER";

  useEffect(() => {
    void campusService
      .getCameras()
      .then(setCameras)
      .catch(() => undefined);
  }, []);

  const loadAlerts = useCallback(async () => {
    setError(null);
    try {
      const res = await campusService.getAlerts({
        status: statusFilter || undefined,
        type: typeFilter || undefined,
        cameraId: cameraFilter || undefined,
        dateFrom: dateFrom || undefined,
        dateTo: dateTo || undefined,
        search: search || undefined,
        limit: 100,
      });
      setAlerts(res.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load alerts.");
    }
  }, [statusFilter, typeFilter, cameraFilter, dateFrom, dateTo, search]);

  useEffect(() => {
    void loadAlerts();
  }, [loadAlerts]);

  const resetFilters = () => {
    setStatusFilter("");
    setTypeFilter("");
    setCameraFilter("");
    setDateFrom("");
    setDateTo("");
    setSearch("");
  };

  const handleMarkReviewed = async (alertId: string) => {
    setError(null);
    try {
      await campusService.reviewAlert(alertId, "REVIEWED", reviewNotes[alertId]);
      setMessage("Alert marked as REVIEWED.");
      await loadAlerts();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update alert.");
    }
  };

  const handleResolve = async (alertId: string) => {
    setError(null);
    try {
      await campusService.resolveAlert(alertId, reviewNotes[alertId]);
      setMessage("Alert resolved.");
      await loadAlerts();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resolve alert.");
    }
  };

  return (
    <AppShell
      title="Security Alerts Queue"
      subtitle="Human-in-the-loop verification workflow for unrecognized and borderline events"
    >
      {error && <AlertBanner tone="danger" message={error} onDismiss={() => setError(null)} />}
      {message && (
        <AlertBanner tone="success" message={message} onDismiss={() => setMessage(null)} />
      )}

      <Card padding="md">
        <Stack gap={4}>
          <Row between>
            <Typography variant="h3" tone="primary">
              Advanced Alert Filters ({alerts.length})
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
                    "campus-security-alerts.csv",
                    ["Timestamp", "Type", "Label", "Camera", "Confidence", "Status", "Reviewed By", "Notes"],
                    alerts.map((a) => [
                      a.timestamp,
                      a.type,
                      a.label,
                      a.camera_name,
                      formatConfidence(a.confidence),
                      a.status,
                      a.reviewed_by ?? "",
                      a.notes ?? "",
                    ])
                  )
                }
              >
                <Download size={15} />
                Export CSV
              </Button>
              <Button variant="secondary" onClick={() => void loadAlerts()}>
                <RefreshCw size={15} />
                Refresh Queue
              </Button>
            </Row>
          </Row>

          <Grid columns={3}>
            <Select
              label="Alert Status"
              name="alertStatus"
              value={statusFilter}
              onChange={setStatusFilter}
              options={[
                { value: "", label: "All Alert States" },
                { value: "PENDING", label: "Pending Verification" },
                { value: "REVIEWED", label: "Reviewed" },
                { value: "RESOLVED", label: "Resolved" },
              ]}
            />
            <Select
              label="Alert Type"
              name="alertType"
              value={typeFilter}
              onChange={setTypeFilter}
              options={[
                { value: "", label: "All Types" },
                { value: "UNRECOGNIZED_PERSON", label: "Unrecognized / Not Verified" },
                { value: "REVIEW_REQUIRED", label: "Pending Verification" },
                { value: "DANGER_ZONE", label: "Danger Zone Hazard" },
              ]}
            />
            <Select
              label="Camera"
              name="alertCamera"
              value={cameraFilter}
              onChange={setCameraFilter}
              options={[
                { value: "", label: "All Cameras" },
                ...cameras.map((c) => ({ value: c.id, label: c.name })),
              ]}
            />
            <Input
              label="Date From"
              name="alertFrom"
              type="date"
              value={dateFrom}
              onChange={setDateFrom}
            />
            <Input
              label="Date To"
              name="alertTo"
              type="date"
              value={dateTo}
              onChange={setDateTo}
            />
            <Input
              label="Search Notes / Reviewer / Camera"
              name="alertSearch"
              placeholder="Search..."
              value={search}
              onChange={setSearch}
            />
          </Grid>

          <DataTable
            rows={alerts}
            rowKey={(row) => row.id}
            emptyMessage="No security alerts found for this filter."
            columns={[
              {
                key: "snapshot",
                header: "Snapshot",
                render: (row) => (
                  <SnapshotImage url={row.snapshot_url} alt={`Snapshot for ${row.camera_name}`} />
                ),
              },
              {
                key: "label",
                header: "Classification",
                render: (row) => (
                  <Stack gap={1}>
                    <Typography variant="body" tone="primary">
                      {row.label}
                    </Typography>
                    <Typography variant="mono" tone="muted">
                      Similarity: {formatConfidence(row.confidence)}
                    </Typography>
                  </Stack>
                ),
              },
              {
                key: "camera",
                header: "Camera",
                render: (row) => (
                  <Typography variant="body" tone="secondary">
                    {row.camera_name}
                  </Typography>
                ),
              },
              {
                key: "time",
                header: "Detected At",
                render: (row) => (
                  <Typography variant="mono" tone="muted">
                    {formatTimestamp(row.timestamp)}
                  </Typography>
                ),
              },
              {
                key: "status",
                header: "Status",
                render: (row) => (
                  <Stack gap={1}>
                    <Badge tone={statusBadgeTone(row.status)}>
                      {formatStatusLabel(row.status)}
                    </Badge>
                    {row.reviewed_by && (
                      <Typography variant="caption" tone="muted">
                        By {row.reviewed_by}
                      </Typography>
                    )}
                  </Stack>
                ),
              },
              {
                key: "actions",
                header: "Security Review",
                render: (row) =>
                  canModifyAlerts && row.status !== "RESOLVED" ? (
                    <Stack gap={2}>
                      <Input
                        label="Verification Notes"
                        name={`notes-${row.id}`}
                        placeholder="e.g. Visitor issued guest pass"
                        value={reviewNotes[row.id] ?? row.notes ?? ""}
                        onChange={(val) =>
                          setReviewNotes((prev) => ({ ...prev, [row.id]: val }))
                        }
                      />
                      <Row gap={2}>
                        {row.status === "PENDING" && (
                          <Button
                            variant="secondary"
                            size="sm"
                            onClick={() => void handleMarkReviewed(row.id)}
                          >
                            <Eye size={14} />
                            Mark Reviewed
                          </Button>
                        )}
                        <Button
                          variant="success"
                          size="sm"
                          onClick={() => void handleResolve(row.id)}
                        >
                          <CheckCircle2 size={14} />
                          Resolve
                        </Button>
                        {row.snapshot_url && user?.role === "SUPER_ADMIN" && (
                          <Button
                            variant="secondary"
                            size="sm"
                            onClick={() =>
                              navigate("/persons/register", {
                                state: { snapshotUrl: row.snapshot_url },
                              })
                            }
                          >
                            <UserPlus size={14} />
                            Enroll
                          </Button>
                        )}
                      </Row>
                    </Stack>
                  ) : (
                    <Typography variant="caption" tone="muted">
                      {row.notes || "Completed"}
                    </Typography>
                  ),
              },
            ]}
          />
        </Stack>
      </Card>
    </AppShell>
  );
};
