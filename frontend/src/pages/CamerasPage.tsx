import React, { useCallback, useEffect, useRef, useState } from "react";
import { Camera, Play, Plus, Square, Zap } from "lucide-react";
import { WebcamMonitorCanvas } from "../components/camera/WebcamMonitorCanvas";
import { AppShell } from "../components/layout/AppShell";
import { AlertBanner } from "../components/ui/AlertBanner";
import { Badge, statusBadgeTone } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { Checkbox, Input, Select } from "../components/ui/FormControls";
import { FormBlock, Grid, Row, Stack } from "../components/ui/Layout";
import { Typography } from "../components/ui/Typography";
import { useAuth } from "../hooks/useAuth";
import { campusService } from "../services/campusService";
import type {
  CameraPublic,
  CameraType,
  DangerZoneResult,
  DepartmentPublic,
  FaceMatchResult,
  ObjectDetectionResult,
  ProcessFrameResponse,
} from "../types/api";
import { formatConfidence, formatStatusLabel } from "../utils/formatters";

export const CamerasPage: React.FC = () => {
  const { user } = useAuth();
  const [cameras, setCameras] = useState<CameraPublic[]>([]);
  const [departments, setDepartments] = useState<DepartmentPublic[]>([]);
  const [selectedCameraId, setSelectedCameraId] = useState("");
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [streamingActive, setStreamingActive] = useState(false);
  const [lastResponse, setLastResponse] = useState<ProcessFrameResponse | null>(null);
  const [results, setResults] = useState<FaceMatchResult[]>([]);
  const [objects, setObjects] = useState<ObjectDetectionResult[]>([]);
  const [dangerZones, setDangerZones] = useState<DangerZoneResult[]>([]);
  const [detectObjects, setDetectObjects] = useState(true);
  const [objectBackend, setObjectBackend] = useState<"yolo" | "owlvit">("yolo");
  const [detectDangerZones, setDetectDangerZones] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [frameSize, setFrameSize] = useState<{ width: number; height: number } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  // Add camera form state
  const [newName, setNewName] = useState("");
  const [newLocation, setNewLocation] = useState("");
  const [newType, setNewType] = useState<CameraType>("BROWSER_WEBCAM");
  const [newStreamUrl, setNewStreamUrl] = useState("");
  const [newDeptId, setNewDeptId] = useState("");

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const frameIndexRef = useRef(0);
  const inFlightRef = useRef(false);
  const queuedManualRef = useRef(false);

  const loadMetadata = useCallback(async () => {
    try {
      const [cams, depts] = await Promise.all([
        campusService.getCameras(),
        campusService.getDepartments(),
      ]);
      setCameras(cams);
      setDepartments(depts);
      if (cams.length > 0 && !selectedCameraId) {
        setSelectedCameraId(cams[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load cameras.");
    }
  }, [selectedCameraId]);

  useEffect(() => {
    void loadMetadata();
  }, [loadMetadata]);

  const stopCamera = useCallback(() => {
    setStreamingActive(false);
    setStream((prev) => {
      if (prev) {
        prev.getTracks().forEach((t) => t.stop());
      }
      return null;
    });
    setResults([]);
    setObjects([]);
    setDangerZones([]);
  }, []);

  useEffect(() => {
    return () => {
      if (stream) {
        stream.getTracks().forEach((t) => t.stop());
      }
    };
  }, [stream]);

  const captureAndProcess = useCallback(
    async (forceRecognize = false) => {
      const video = videoRef.current;
      if (!selectedCameraId) {
        if (forceRecognize) setError("Please select a camera source first.");
        return;
      }
      if (!video || video.videoWidth === 0 || video.videoHeight === 0) {
        if (forceRecognize) {
          setError("Camera feed is still initializing. Wait a second and try Analyze Now again.");
        }
        return;
      }
      if (inFlightRef.current) {
        if (forceRecognize) {
          queuedManualRef.current = true;
          setAnalyzing(true);
          setStatusMessage("Previous frame is finishing; queued immediate analysis...");
        }
        return;
      }

      inFlightRef.current = true;
      if (forceRecognize) {
        setAnalyzing(true);
        setError(null);
      }
      try {
        const canvas = document.createElement("canvas");
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;

        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        const frameBase64 = canvas.toDataURL("image/jpeg", 0.82);
        const idx = frameIndexRef.current++;

        const res = await campusService.processCameraFrame({
          cameraId: selectedCameraId,
          frameBase64,
          frameIndex: idx,
          forceRecognize,
          detectObjects,
          objectBackend,
          detectDangerZones,
        });

        setLastResponse(res);
        setFrameSize({ width: res.frame_width, height: res.frame_height });
        if (res.processed) {
          setResults(res.results);
          setObjects(res.objects ?? []);
          setDangerZones(res.danger_zones ?? []);
          if (forceRecognize) {
            setStatusMessage(
              `Analyzed frame: ${res.faces_detected} face(s), ${res.objects_detected ?? 0} object(s), ${res.danger_zones_detected ?? 0} hazard(s) (${res.processing_ms}ms).`
            );
          }
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Frame processing failed.");
      } finally {
        inFlightRef.current = false;
        if (forceRecognize) {
          setAnalyzing(false);
        }
        if (queuedManualRef.current) {
          queuedManualRef.current = false;
          void captureAndProcess(true);
        }
      }
    },
    [selectedCameraId, detectObjects, objectBackend, detectDangerZones]
  );

  useEffect(() => {
    if (!streamingActive || !stream) return;
    const interval = window.setInterval(() => {
      void captureAndProcess(false);
    }, 1500);
    return () => window.clearInterval(interval);
  }, [streamingActive, stream, captureAndProcess]);

  const startCamera = async () => {
    setError(null);
    setStatusMessage(null);
    if (!navigator.mediaDevices?.getUserMedia) {
      setError("Browser webcam access requires HTTPS or localhost with camera permissions.");
      return;
    }
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 960 }, height: { ideal: 540 }, facingMode: "user" },
        audio: false,
      });
      setStream(media);
      setStreamingActive(true);
      setStatusMessage("Browser webcam active. Sending frames to AI recognition pipeline.");
    } catch {
      setError("Unable to access webcam. Check browser permission settings.");
    }
  };

  const handleAddCamera = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    try {
      const created = await campusService.createCamera({
        name: newName,
        location: newLocation,
        type: newType,
        stream_url: newStreamUrl || undefined,
        department_id: newDeptId || undefined,
        status: "ONLINE",
      });
      setNewName("");
      setNewLocation("");
      setNewStreamUrl("");
      setStatusMessage(`Camera "${created.name}" registered.`);
      await loadMetadata();
      setSelectedCameraId(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create camera.");
    }
  };

  const canManageCameras =
    user?.role === "SUPER_ADMIN" || user?.role === "SECURITY_OFFICER";

  return (
    <AppShell
      title="Live Camera Monitoring"
      subtitle="Browser/laptop webcam capture with real-time face detection, embedding comparison, and department routing"
    >
      {error && <AlertBanner tone="danger" message={error} onDismiss={() => setError(null)} />}
      {statusMessage && (
        <AlertBanner
          tone="info"
          message={statusMessage}
          onDismiss={() => setStatusMessage(null)}
        />
      )}

      <Grid columns="main-aside">
        <Card padding="md">
          <Stack gap={4}>
            <Row between>
              <Row gap={3}>
                <Select
                  label="Active Camera Source"
                  name="cameraSelect"
                  value={selectedCameraId}
                  onChange={setSelectedCameraId}
                  options={cameras.map((c) => ({
                    value: c.id,
                    label: `${c.name} (${c.location})`,
                  }))}
                />
              </Row>

              <Row gap={2}>
                {!streamingActive ? (
                  <Button
                    variant="primary"
                    onClick={startCamera}
                    disabled={!selectedCameraId}
                  >
                    <Play size={16} />
                    Start Camera
                  </Button>
                ) : (
                  <>
                    <Button
                      variant="secondary"
                      disabled={analyzing}
                      onClick={() => void captureAndProcess(true)}
                    >
                      <Zap size={16} />
                      {analyzing ? "Analyzing..." : "Analyze Now"}
                    </Button>
                    <Button variant="danger" onClick={stopCamera}>
                      <Square size={16} />
                      Stop Camera
                    </Button>
                  </>
                )}
              </Row>
            </Row>

            <WebcamMonitorCanvas
              stream={stream}
              results={results}
              objects={objects}
              dangerZones={dangerZones}
              frameSize={frameSize}
              videoRef={videoRef}
            />

            <Grid columns={2}>
              <Select
                label="Object Detection Model"
                name="objectBackend"
                value={objectBackend}
                onChange={(v) => setObjectBackend(v as "yolo" | "owlvit")}
                options={[
                  { value: "yolo", label: "Fast YOLOv4-tiny (80 COCO items, ~100ms)" },
                  { value: "owlvit", label: "Detailed OwlViT (Pen, Pencil, Cloth, Book...)" },
                ]}
              />
              <Stack gap={2}>
                <Checkbox
                  label="Enable Object Detection"
                  checked={detectObjects}
                  onChange={setDetectObjects}
                />
                <Checkbox
                  label="Detect Danger Zones (Fire, Manhole Pit, River, Canal, Cyclone)"
                  checked={detectDangerZones}
                  onChange={setDetectDangerZones}
                />
              </Stack>
            </Grid>

            <Row between>
              <Row gap={2}>
                <Badge tone={streamingActive ? "success" : "neutral"}>
                  {streamingActive ? "LIVE STREAMING" : "STANDBY"}
                </Badge>
                {lastResponse && (
                  <Badge tone="info">
                    Faces: {lastResponse.faces_detected} | Objects: {lastResponse.objects_detected ?? 0} | Hazards: {lastResponse.danger_zones_detected ?? 0} | {lastResponse.processing_ms}ms
                  </Badge>
                )}
              </Row>
              {lastResponse?.skipped_reason && (
                <Typography variant="caption" tone="muted">
                  {lastResponse.skipped_reason}
                </Typography>
              )}
            </Row>
          </Stack>
        </Card>

        <Stack gap={4}>
          <Card padding="md">
            <Stack gap={3}>
              <Typography variant="h3" tone="primary">
                Live Recognition Results
              </Typography>

              {results.length === 0 ? (
                <Card subtle padding="md">
                  <Typography variant="body" tone="muted">
                    Start the camera or click &ldquo;Analyze Now&rdquo; to detect and verify faces.
                  </Typography>
                </Card>
              ) : (
                <Stack gap={3}>
                  {results.map((face, idx) => (
                    <Card key={`${idx}-${face.bbox.x}`} subtle padding="sm">
                      <Stack gap={2}>
                        <Row between>
                          <Typography variant="h3" tone="primary">
                            {face.label}
                          </Typography>
                          <Badge tone={statusBadgeTone(face.match_status)}>
                            {formatStatusLabel(face.match_status)}
                          </Badge>
                        </Row>
                        <Row gap={2}>
                          <Typography variant="mono" tone="secondary">
                            Confidence: {formatConfidence(face.confidence)}
                          </Typography>
                          {face.department_code && (
                            <Badge tone="info">Dept: {face.department_code}</Badge>
                          )}
                        </Row>
                        {face.quality_reason && (
                          <Typography variant="caption" tone="warning">
                            {face.quality_reason}
                          </Typography>
                        )}
                      </Stack>
                    </Card>
                  ))}
                </Stack>
              )}
            </Stack>
          </Card>

          <Card padding="md">
            <Stack gap={3}>
              <Typography variant="h3" tone="primary">
                Danger Zone Proximity ({dangerZones.length})
              </Typography>
              {dangerZones.length === 0 ? (
                <Card subtle padding="sm">
                  <Typography variant="body" tone="muted">
                    No environmental hazards (Fire, Manhole Pit, River, Canal, Cyclone) detected in frame.
                  </Typography>
                </Card>
              ) : (
                <Stack gap={2}>
                  {dangerZones.map((hz, idx) => (
                    <Card key={`${hz.hazard_type}-${idx}`} subtle padding="sm">
                      <Stack gap={1}>
                        <Row between>
                          <Badge tone={hz.person_nearby ? "danger" : "warning"}>
                            {hz.hazard_type} ({hz.severity})
                          </Badge>
                          <Typography variant="mono" tone="muted">
                            {formatConfidence(hz.confidence)}
                          </Typography>
                        </Row>
                        {hz.person_nearby && (
                          <Typography variant="caption" tone="danger">
                            ALERT SENT: {hz.affected_person_name ?? "Person"} beside danger zone!
                          </Typography>
                        )}
                      </Stack>
                    </Card>
                  ))}
                </Stack>
              )}
            </Stack>
          </Card>

          <Card padding="md">
            <Stack gap={3}>
              <Typography variant="h3" tone="primary">
                Detected Objects ({objects.length})
              </Typography>
              {objects.length === 0 ? (
                <Card subtle padding="sm">
                  <Typography variant="body" tone="muted">
                    Hold a pen, book, pencil, cloth, phone, or laptop in front of the camera to see its detected name.
                  </Typography>
                </Card>
              ) : (
                <Row gap={2}>
                  {objects.map((obj, idx) => (
                    <Badge key={`${obj.label}-${idx}`} tone="info">
                      {obj.label} ({formatConfidence(obj.confidence)})
                    </Badge>
                  ))}
                </Row>
              )}
            </Stack>
          </Card>

          {canManageCameras && (
            <Card padding="md">
              <Stack gap={3}>
                <Row gap={2}>
                  <Camera size={18} />
                  <Typography variant="h3" tone="primary">
                    Register Camera / IP Stream
                  </Typography>
                </Row>
                <FormBlock onSubmit={handleAddCamera}>
                  <Input
                    label="Camera Name"
                    name="cameraName"
                    placeholder="e.g. Library North Gate"
                    value={newName}
                    onChange={setNewName}
                    required
                  />
                  <Input
                    label="Location"
                    name="cameraLocation"
                    placeholder="e.g. Central Library Floor 1"
                    value={newLocation}
                    onChange={setNewLocation}
                    required
                  />
                  <Select
                    label="Camera Type"
                    name="cameraType"
                    value={newType}
                    onChange={(v) => setNewType(v as CameraType)}
                    options={[
                      { value: "BROWSER_WEBCAM", label: "Browser / Laptop Webcam" },
                      { value: "RTSP", label: "RTSP IP Camera (Future CCTV)" },
                      { value: "HTTP_STREAM", label: "HTTP MJPEG Stream" },
                    ]}
                  />
                  {newType !== "BROWSER_WEBCAM" && (
                    <Input
                      label="Stream URL"
                      name="streamUrl"
                      placeholder="rtsp://192.168.1.50:554/stream1"
                      value={newStreamUrl}
                      onChange={setNewStreamUrl}
                    />
                  )}
                  <Select
                    label="Assigned Department (Optional)"
                    name="cameraDept"
                    value={newDeptId}
                    onChange={setNewDeptId}
                    options={[
                      { value: "", label: "Campus-Wide (All Departments)" },
                      ...departments.map((d) => ({
                        value: d.id,
                        label: `${d.code} — ${d.name}`,
                      })),
                    ]}
                  />
                  <Button type="submit" variant="secondary" fullWidth>
                    <Plus size={16} />
                    Add Camera
                  </Button>
                </FormBlock>
              </Stack>
            </Card>
          )}
        </Stack>
      </Grid>
    </AppShell>
  );
};
