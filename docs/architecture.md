# System Architecture

## Layered Design

The codebase enforces strict separation across five layers:

1. **Presentation Layer**:
   - Backend: FastAPI routers (`backend/api/*.py`) handling HTTP validation, status codes, and response serialization.
   - Frontend: React pages (`frontend/src/pages/*.tsx`) composed strictly from reusable design-system components (`frontend/src/components/ui/*`).
2. **Module / Orchestration Layer**:
   - `backend/services/camera_service.py`: Frame skip, recognition interval throttling, snapshot storage, and pipeline coordination.
   - `backend/services/routing_service.py`: Dynamic department lookup and detection/alert creation.
   - `backend/services/notification_service.py`: In-dashboard notifications with extensible `NotificationChannel` adapters for future Email/Web Push.
3. **Domain & AI Layer**:
   - `ai/recognition/detector.py`: `BaseFaceDetector` & `YuNetFaceDetector`.
   - `ai/embeddings/embedder.py`: `BaseFaceEmbedder` & `SFaceEmbedder`.
   - `ai/recognition/matcher.py`: Conservative cosine-similarity matcher with ambiguity guard.
   - `ai/preprocessing/image_utils.py`: Base64 decoding, cropping, sharpness/illumination quality checks.
4. **Repository / Data Access Layer**:
   - `backend/repositories/base.py`: Unified interface switching cleanly between Cloud Firestore and the in-memory store.
   - Dedicated repositories for `persons`, `departments`, `cameras`, `detections`, `alerts`, `users`, `notifications`, `audit_logs`, and `system_settings`.
5. **Infrastructure Layer**:
   - `backend/config.py`, `backend/firebase_config.py`, `backend/services/firebase_service.py`, `backend/utils/logger.py`, `backend/utils/security.py`.

## Browser-First Camera Architecture

Cloud-hosted servers cannot access a user's local `/dev/video0`. Therefore:
- The React frontend captures webcam frames via `navigator.mediaDevices.getUserMedia` over HTTPS/localhost and sends compressed JPEG frames to `POST /api/detections/process`.
- `CameraType` already models `BROWSER_WEBCAM`, `RTSP`, and `HTTP_STREAM` so an external worker or edge ingestion bridge can push frames from CCTV/IP cameras into the exact same recognition & routing pipeline later.
