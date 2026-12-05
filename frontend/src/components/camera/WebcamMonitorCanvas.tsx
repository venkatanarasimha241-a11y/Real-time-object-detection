import React, { useEffect, useRef } from "react";
import type { FaceMatchResult, ObjectDetectionResult } from "../../types/api";
import { formatConfidence } from "../../utils/formatters";
import { Typography } from "../ui/Typography";

export interface WebcamMonitorCanvasProps {
  stream: MediaStream | null;
  results: FaceMatchResult[];
  objects?: ObjectDetectionResult[];
  frameSize: { width: number; height: number } | null;
  videoRef: React.RefObject<HTMLVideoElement>;
}

function colorForStatus(status: FaceMatchResult["match_status"]): string {
  switch (status) {
    case "MATCHED":
      return "#059669";
    case "REVIEW_REQUIRED":
      return "#d97706";
    default:
      return "#e11d48";
  }
}

export const WebcamMonitorCanvas: React.FC<WebcamMonitorCanvasProps> = ({
  stream,
  results,
  objects = [],
  frameSize,
  videoRef,
}) => {
  const overlayRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const videoEl = videoRef.current;
    if (!videoEl) return;
    if (stream) {
      videoEl.srcObject = stream;
      void videoEl.play().catch(() => {
        // Autoplay may require gesture on some browsers
      });
    } else {
      videoEl.srcObject = null;
    }
  }, [stream, videoRef]);

  useEffect(() => {
    const canvas = overlayRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const width = frameSize?.width ?? canvas.clientWidth ?? 640;
    const height = frameSize?.height ?? canvas.clientHeight ?? 360;
    if (canvas.width !== width) canvas.width = width;
    if (canvas.height !== height) canvas.height = height;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Draw detected everyday objects (violet boxes + object name)
    for (const obj of objects) {
      const { x, y, width: bw, height: bh } = obj.bbox;
      const objColor = "#7c3aed";

      ctx.strokeStyle = objColor;
      ctx.lineWidth = 2.5;
      ctx.setLineDash([6, 4]);
      ctx.strokeRect(x, y, bw, bh);
      ctx.setLineDash([]);

      const objLabel = `${obj.label} (${formatConfidence(obj.confidence)})`;
      ctx.font = "600 13px Inter, sans-serif";
      const metrics = ctx.measureText(objLabel);
      const pillW = Math.max(metrics.width + 14, 96);
      const pillH = 24;
      const pillY = Math.max(0, y - pillH - 2);

      ctx.fillStyle = objColor;
      ctx.fillRect(x, pillY, pillW, pillH);
      ctx.fillStyle = "#ffffff";
      ctx.fillText(objLabel, x + 7, pillY + 16);
    }

    for (const face of results) {
      const { x, y, width: bw, height: bh } = face.bbox;
      const stroke = colorForStatus(face.match_status);

      ctx.strokeStyle = stroke;
      ctx.lineWidth = 3;
      ctx.strokeRect(x, y, bw, bh);

      const confText =
        face.confidence > 0 ? ` (${formatConfidence(face.confidence)})` : "";
      const labelText = `${face.label}${confText}`;

      ctx.font = "600 14px Inter, sans-serif";
      const metrics = ctx.measureText(labelText);
      const pillW = Math.max(metrics.width + 16, 120);
      const pillH = 26;
      const pillY = Math.max(0, y - pillH - 4);

      ctx.fillStyle = stroke;
      ctx.fillRect(x, pillY, pillW, pillH);

      ctx.fillStyle = "#ffffff";
      ctx.fillText(labelText, x + 8, pillY + 18);
    }
  }, [results, objects, frameSize]);

  return (
    <div className="camera-stage">
      {stream ? (
        <>
          <video ref={videoRef} className="camera-video" muted playsInline />
          <canvas ref={overlayRef} className="camera-overlay-canvas" />
        </>
      ) : (
        <Typography variant="body" tone="secondary">
          Camera inactive. Click &ldquo;Start Camera&rdquo; to request browser webcam access.
        </Typography>
      )}
    </div>
  );
};
