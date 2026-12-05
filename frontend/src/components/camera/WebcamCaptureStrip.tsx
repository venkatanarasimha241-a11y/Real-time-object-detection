import React, { useCallback, useEffect, useRef, useState } from "react";
import { Camera, Trash2 } from "lucide-react";
import { Button } from "../ui/Button";
import { Card } from "../ui/Card";
import { Row, Stack } from "../ui/Layout";
import { Typography } from "../ui/Typography";
import { AlertBanner } from "../ui/AlertBanner";

export interface WebcamCaptureStripProps {
  images: string[];
  onAddImage: (base64DataUrl: string) => void;
  onRemoveImage: (index: number) => void;
}

export const WebcamCaptureStrip: React.FC<WebcamCaptureStripProps> = ({
  images,
  onAddImage,
  onRemoveImage,
}) => {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const [stream, setStream] = useState<MediaStream | null>(null);
  const [camError, setCamError] = useState<string | null>(null);

  const stopCam = useCallback(() => {
    setStream((prev) => {
      if (prev) {
        prev.getTracks().forEach((t) => t.stop());
      }
      return null;
    });
  }, []);

  useEffect(() => {
    return () => {
      if (stream) {
        stream.getTracks().forEach((t) => t.stop());
      }
    };
  }, [stream]);

  useEffect(() => {
    const el = videoRef.current;
    if (el && stream) {
      el.srcObject = stream;
      void el.play().catch(() => undefined);
    }
  }, [stream]);

  const startCam = async () => {
    setCamError(null);
    if (!navigator.mediaDevices?.getUserMedia) {
      setCamError("Browser camera API is unavailable. Use HTTPS or upload image files.");
      return;
    }
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: "user" },
        audio: false,
      });
      setStream(media);
    } catch {
      setCamError("Camera permission denied or no webcam found on this device.");
    }
  };

  const captureSnapshot = () => {
    const video = videoRef.current;
    if (!video || video.videoWidth === 0) return;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    onAddImage(canvas.toDataURL("image/jpeg", 0.9));
  };

  return (
    <Card subtle padding="md">
      <Stack gap={3}>
        <Row between>
          <Typography variant="h3" tone="primary">
            Webcam Face Capture ({images.length} selected)
          </Typography>
          <Row gap={2}>
            {!stream ? (
              <Button variant="secondary" size="sm" onClick={startCam}>
                <Camera size={15} />
                Enable Webcam
              </Button>
            ) : (
              <>
                <Button variant="primary" size="sm" onClick={captureSnapshot}>
                  Capture Face Sample
                </Button>
                <Button variant="ghost" size="sm" onClick={stopCam}>
                  Stop
                </Button>
              </>
            )}
          </Row>
        </Row>

        {camError && <AlertBanner tone="warning" message={camError} />}

        {stream && (
          <div className="camera-stage">
            <video ref={videoRef} className="camera-video" muted playsInline />
          </div>
        )}

        {images.length > 0 && (
          <div className="thumb-grid">
            {images.map((src, idx) => (
              <div key={`${idx}-${src.slice(0, 24)}`} className="thumb-item">
                <img src={src} alt={`Face sample ${idx + 1}`} />
                <Button
                  variant="danger"
                  size="sm"
                  onClick={() => onRemoveImage(idx)}
                >
                  <Trash2 size={12} />
                </Button>
              </div>
            ))}
          </div>
        )}
      </Stack>
    </Card>
  );
};
