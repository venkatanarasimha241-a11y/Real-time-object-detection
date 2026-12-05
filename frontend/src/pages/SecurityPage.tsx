import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Camera, CheckCircle2, ShieldAlert } from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { AlertBanner } from "../components/ui/AlertBanner";
import { Badge, statusBadgeTone } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { StatCard } from "../components/ui/DataTable";
import { Grid, Row, Stack } from "../components/ui/Layout";
import { SnapshotImage } from "../components/ui/SnapshotImage";
import { Typography } from "../components/ui/Typography";
import { campusService } from "../services/campusService";
import type { AlertPublic, CameraPublic } from "../types/api";
import { formatConfidence, formatStatusLabel, formatTimestamp } from "../utils/formatters";

export const SecurityPage: React.FC = () => {
  const navigate = useNavigate();
  const [cameras, setCameras] = useState<CameraPublic[]>([]);
  const [pendingAlerts, setPendingAlerts] = useState<AlertPublic[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadCenter = useCallback(async () => {
    setError(null);
    try {
      const [camRes, alertRes] = await Promise.all([
        campusService.getCameras(),
        campusService.getAlerts({ status: "PENDING", limit: 25 }),
      ]);
      setCameras(camRes);
      setPendingAlerts(alertRes.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load security center.");
    }
  }, []);

  useEffect(() => {
    void loadCenter();
  }, [loadCenter]);

  const quickResolve = async (alertId: string) => {
    try {
      await campusService.resolveAlert(alertId, "Verified by Security Desk.");
      setNotice("Alert resolved.");
      await loadCenter();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to resolve alert.");
    }
  };

  return (
    <AppShell
      title="Security Operations Center"
      subtitle="Active campus camera nodes and unverified person alerts requiring officer action"
    >
      {error && <AlertBanner tone="danger" message={error} onDismiss={() => setError(null)} />}
      {notice && (
        <AlertBanner tone="success" message={notice} onDismiss={() => setNotice(null)} />
      )}

      <Grid columns={3}>
        <StatCard
          label="Active Cameras"
          value={cameras.filter((c) => c.status === "ONLINE").length}
          hint={`${cameras.length} total configured`}
          icon={<Camera size={18} />}
        />
        <StatCard
          label="Pending Alerts"
          value={pendingAlerts.length}
          hint="Requires security review"
          icon={<ShieldAlert size={18} />}
        />
        <Card padding="md">
          <Stack gap={2}>
            <Typography variant="caption" tone="muted">
              Rapid Action
            </Typography>
            <Button variant="primary" onClick={() => navigate("/cameras")}>
              Open Live Camera Feed
            </Button>
            <Button variant="secondary" onClick={() => navigate("/alerts")}>
              Open Full Alert History
            </Button>
          </Stack>
        </Card>
      </Grid>

      <Grid columns="main-aside">
        <Card padding="md">
          <Stack gap={3}>
            <Typography variant="h3" tone="primary">
              Unrecognized & Pending Verification Alerts
            </Typography>
            {pendingAlerts.length === 0 ? (
              <Card subtle padding="md">
                <Typography variant="body" tone="muted">
                  No active alerts awaiting security review.
                </Typography>
              </Card>
            ) : (
              <Stack gap={3}>
                {pendingAlerts.map((alert) => (
                  <Card key={alert.id} subtle padding="md">
                    <Row between>
                      <Row gap={3}>
                        <SnapshotImage url={alert.snapshot_url} alt={alert.camera_name} />
                        <Stack gap={1}>
                          <Row gap={2}>
                            <Badge tone={statusBadgeTone(alert.status)}>
                              {formatStatusLabel(alert.status)}
                            </Badge>
                            <Typography variant="h3" tone="primary">
                              {alert.label}
                            </Typography>
                          </Row>
                          <Typography variant="body" tone="secondary">
                            Camera: {alert.camera_name}
                          </Typography>
                          <Typography variant="mono" tone="muted">
                            {formatTimestamp(alert.timestamp)} | Confidence:{" "}
                            {formatConfidence(alert.confidence)}
                          </Typography>
                        </Stack>
                      </Row>
                      <Button
                        variant="success"
                        size="sm"
                        onClick={() => void quickResolve(alert.id)}
                      >
                        <CheckCircle2 size={14} />
                        Verify & Resolve
                      </Button>
                    </Row>
                  </Card>
                ))}
              </Stack>
            )}
          </Stack>
        </Card>

        <Card padding="md">
          <Stack gap={3}>
            <Typography variant="h3" tone="primary">
              Camera Node Health
            </Typography>
            {cameras.map((cam) => (
              <Card key={cam.id} subtle padding="sm">
                <Row between>
                  <Stack gap={1}>
                    <Typography variant="body" tone="primary">
                      {cam.name}
                    </Typography>
                    <Typography variant="caption" tone="muted">
                      {cam.location} ({cam.type})
                    </Typography>
                  </Stack>
                  <Badge tone={statusBadgeTone(cam.status)}>{cam.status}</Badge>
                </Row>
              </Card>
            ))}
          </Stack>
        </Card>
      </Grid>
    </AppShell>
  );
};
