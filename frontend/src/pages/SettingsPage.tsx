import React, { useEffect, useState } from "react";
import { Save } from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { AlertBanner } from "../components/ui/AlertBanner";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { DataTable } from "../components/ui/DataTable";
import { Checkbox, Input } from "../components/ui/FormControls";
import { FormBlock, Grid, Row, Stack } from "../components/ui/Layout";
import { Typography } from "../components/ui/Typography";
import { useAuth } from "../hooks/useAuth";
import { campusService } from "../services/campusService";
import type { AuditLogEntry, HealthResponse, SystemSettingsPublic } from "../types/api";
import { formatTimestamp } from "../utils/formatters";

export const SettingsPage: React.FC = () => {
  const { user } = useAuth();
  const [settings, setSettings] = useState<SystemSettingsPublic | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>([]);
  const [matchThr, setMatchThr] = useState("0.45");
  const [reviewThr, setReviewThr] = useState("0.34");
  const [frameSkip, setFrameSkip] = useState("2");
  const [recInterval, setRecInterval] = useState("1.5");
  const [minFaceSize, setMinFaceSize] = useState("48");
  const [saveSnapshots, setSaveSnapshots] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    void Promise.all([campusService.getSettings(), campusService.getHealth()])
      .then(([cfg, hlth]) => {
        setSettings(cfg);
        setHealth(hlth);
        setMatchThr(String(cfg.face_match_threshold));
        setReviewThr(String(cfg.face_review_threshold));
        setFrameSkip(String(cfg.frame_skip));
        setRecInterval(String(cfg.recognition_interval));
        setMinFaceSize(String(cfg.min_face_size));
        setSaveSnapshots(cfg.save_unrecognized_snapshots);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to load settings.");
      });

    if (user?.role === "SUPER_ADMIN") {
      void campusService
        .getAuditLogs(25)
        .then(setAuditLogs)
        .catch(() => undefined);
    }
  }, [user?.role]);

  const handleSave = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      const updated = await campusService.updateSettings({
        face_match_threshold: Number(matchThr),
        face_review_threshold: Number(reviewThr),
        frame_skip: Number(frameSkip),
        recognition_interval: Number(recInterval),
        min_face_size: Number(minFaceSize),
        save_unrecognized_snapshots: saveSnapshots,
      });
      setSettings(updated);
      setSuccess("Runtime AI and performance settings saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update settings.");
    }
  };

  const isSuperAdmin = user?.role === "SUPER_ADMIN";

  return (
    <AppShell
      title="System Settings & Privacy Governance"
      subtitle="Recognition thresholds, frame optimization parameters, Firebase status, and biometric safeguards"
    >
      {error && <AlertBanner tone="danger" message={error} onDismiss={() => setError(null)} />}
      {success && (
        <AlertBanner tone="success" message={success} onDismiss={() => setSuccess(null)} />
      )}

      <Grid columns={2}>
        <Card padding="md">
          <FormBlock onSubmit={handleSave}>
            <Typography variant="h3" tone="primary">
              AI Pipeline & Matching Configuration
            </Typography>
            <Grid columns={2}>
              <Input
                label="Match Threshold (MATCHED)"
                name="matchThreshold"
                type="number"
                step={0.01}
                min={0.2}
                max={0.95}
                value={matchThr}
                onChange={setMatchThr}
                disabled={!isSuperAdmin}
              />
              <Input
                label="Review Threshold (REVIEW_REQUIRED)"
                name="reviewThreshold"
                type="number"
                step={0.01}
                min={0.1}
                max={0.9}
                value={reviewThr}
                onChange={setReviewThr}
                disabled={!isSuperAdmin}
              />
              <Input
                label="Frame Skip"
                name="frameSkip"
                type="number"
                min={0}
                max={30}
                value={frameSkip}
                onChange={setFrameSkip}
                disabled={!isSuperAdmin}
              />
              <Input
                label="Recognition Interval (seconds)"
                name="recInterval"
                type="number"
                step={0.1}
                min={0.2}
                max={30}
                value={recInterval}
                onChange={setRecInterval}
                disabled={!isSuperAdmin}
              />
              <Input
                label="Min Face Size (px)"
                name="minFaceSize"
                type="number"
                min={24}
                max={400}
                value={minFaceSize}
                onChange={setMinFaceSize}
                disabled={!isSuperAdmin}
              />
            </Grid>

            <Checkbox
              label="Store unrecognized/pending-verification face crops for human security review"
              checked={saveSnapshots}
              onChange={setSaveSnapshots}
            />

            {isSuperAdmin ? (
              <Button type="submit" variant="primary">
                <Save size={16} />
                Save Configuration
              </Button>
            ) : (
              <Badge tone="neutral">Read-only (Super Admin required to modify)</Badge>
            )}
          </FormBlock>
        </Card>

        <Stack gap={4}>
          <Card padding="md">
            <Stack gap={3}>
              <Typography variant="h3" tone="primary">
                Infrastructure & Firebase Status
              </Typography>
              <Row between>
                <Typography variant="body" tone="secondary">
                  Data Backend Mode
                </Typography>
                <Badge tone={health?.database.connected ? "success" : "info"}>
                  {settings?.data_backend_mode ?? health?.database.mode ?? "checking..."}
                </Badge>
              </Row>
              <Row between>
                <Typography variant="body" tone="secondary">
                  AI Face Detector (YuNet)
                </Typography>
                <Badge tone={health?.ai_detector_ready ? "success" : "warning"}>
                  {health?.ai_detector_ready ? "Ready" : "Unavailable"}
                </Badge>
              </Row>
              <Row between>
                <Typography variant="body" tone="secondary">
                  Firebase Storage Bucket
                </Typography>
                <Badge tone={health?.database.storage_configured ? "success" : "neutral"}>
                  {health?.database.storage_configured ? "Connected" : "Local Snapshot Fallback"}
                </Badge>
              </Row>
            </Stack>
          </Card>

          <Card padding="md">
            <Stack gap={2}>
              <Typography variant="h3" tone="primary">
                Biometric Privacy & Responsible Use
              </Typography>
              <Typography variant="body" tone="secondary">
                • Facial embeddings are stored strictly on the backend/Firestore and are never returned by directory or dashboard APIs.
              </Typography>
              <Typography variant="body" tone="secondary">
                • Borderline similarity scores produce &ldquo;Pending Verification&rdquo; rather than forcing an identity match.
              </Typography>
              <Typography variant="body" tone="secondary">
                • Automated recognition events are advisory only and must not be used as the sole basis for disciplinary decisions.
              </Typography>
            </Stack>
          </Card>
        </Stack>
      </Grid>

      {isSuperAdmin && (
        <Card padding="md">
          <Stack gap={3}>
            <Typography variant="h3" tone="primary">
              Recent Security & Biometric Audit Logs
            </Typography>
            <DataTable
              rows={auditLogs}
              rowKey={(row) => `${row.timestamp}-${row.action}-${row.resource_id}`}
              emptyMessage="No audit events recorded yet."
              columns={[
                {
                  key: "ts",
                  header: "Timestamp",
                  render: (row) => (
                    <Typography variant="mono" tone="muted">
                      {formatTimestamp(row.timestamp)}
                    </Typography>
                  ),
                },
                {
                  key: "actor",
                  header: "Actor",
                  render: (row) => (
                    <Typography variant="mono" tone="primary">
                      {row.actor}
                    </Typography>
                  ),
                },
                {
                  key: "action",
                  header: "Action",
                  render: (row) => <Badge tone="info">{row.action}</Badge>,
                },
                {
                  key: "resource",
                  header: "Resource",
                  render: (row) => (
                    <Typography variant="mono" tone="secondary">
                      {row.resource_id}
                    </Typography>
                  ),
                },
                {
                  key: "status",
                  header: "Status",
                  render: (row) => (
                    <Badge tone={row.status === "SUCCESS" ? "success" : "danger"}>
                      {row.status}
                    </Badge>
                  ),
                },
              ]}
            />
          </Stack>
        </Card>
      )}
    </AppShell>
  );
};
