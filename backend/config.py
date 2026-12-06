"""Application configuration loaded exclusively from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_csv(value: str | None, default: List[str]) -> List[str]:
    if not value:
        return default
    items = [item.strip() for item in value.split(",") if item.strip()]
    return items or default


@dataclass(frozen=True)
class Settings:
    """Centralized immutable configuration for backend, AI, and Firebase."""

    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development").lower())
    app_name: str = field(default_factory=lambda: os.getenv("APP_NAME", "Smart Campus AI Security"))
    app_version: str = field(default_factory=lambda: os.getenv("APP_VERSION", "1.0.0"))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO").upper())

    backend_url: str = field(default_factory=lambda: os.getenv("BACKEND_URL", "http://localhost:8000"))
    frontend_url: str = field(default_factory=lambda: os.getenv("FRONTEND_URL", "http://localhost:5173"))
    cors_origins: List[str] = field(
        default_factory=lambda: _parse_csv(
            os.getenv("CORS_ORIGINS"),
            ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
        )
    )

    jwt_secret_key: str = field(
        default_factory=lambda: os.getenv(
            "JWT_SECRET_KEY",
            "dev-only-insecure-secret-change-in-production-9f8e7d6c5b4a",
        )
    )
    jwt_algorithm: str = field(default_factory=lambda: os.getenv("JWT_ALGORITHM", "HS256"))
    jwt_access_token_expire_minutes: int = field(
        default_factory=lambda: int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "480"))
    )

    data_backend: str = field(default_factory=lambda: os.getenv("DATA_BACKEND", "auto").lower())
    firebase_credentials_path: str = field(
        default_factory=lambda: os.getenv("FIREBASE_CREDENTIALS_PATH", "")
    )
    firebase_project_id: str = field(default_factory=lambda: os.getenv("FIREBASE_PROJECT_ID", ""))
    firebase_client_email: str = field(default_factory=lambda: os.getenv("FIREBASE_CLIENT_EMAIL", ""))
    firebase_private_key: str = field(default_factory=lambda: os.getenv("FIREBASE_PRIVATE_KEY", ""))
    firebase_storage_bucket: str = field(
        default_factory=lambda: os.getenv("FIREBASE_STORAGE_BUCKET", "")
    )
    firestore_emulator_host: str = field(
        default_factory=lambda: os.getenv("FIRESTORE_EMULATOR_HOST", "")
    )
    firebase_vapid_public_key: str = field(
        default_factory=lambda: os.getenv("FIREBASE_VAPID_PUBLIC_KEY", "")
    )
    firebase_vapid_private_key: str = field(
        default_factory=lambda: os.getenv("FIREBASE_VAPID_PRIVATE_KEY", "")
    )
    danger_proximity_threshold: float = field(
        default_factory=lambda: float(os.getenv("DANGER_PROXIMITY_THRESHOLD", "0.22"))
    )

    ai_detector_model_path: str = field(
        default_factory=lambda: os.getenv(
            "AI_DETECTOR_MODEL_PATH",
            str(ROOT_DIR / "ai" / "models" / "face_detection_yunet_2023mar.onnx"),
        )
    )
    ai_recognizer_model_path: str = field(
        default_factory=lambda: os.getenv(
            "AI_RECOGNIZER_MODEL_PATH",
            str(ROOT_DIR / "ai" / "models" / "face_recognition_sface_2021dec.onnx"),
        )
    )
    face_match_threshold: float = field(
        default_factory=lambda: float(os.getenv("FACE_MATCH_THRESHOLD", "0.45"))
    )
    face_review_threshold: float = field(
        default_factory=lambda: float(os.getenv("FACE_REVIEW_THRESHOLD", "0.34"))
    )
    face_detection_confidence: float = field(
        default_factory=lambda: float(os.getenv("FACE_DETECTION_CONFIDENCE", "0.65"))
    )
    min_face_size: int = field(default_factory=lambda: int(os.getenv("MIN_FACE_SIZE", "48")))
    min_blur_variance: float = field(
        default_factory=lambda: float(os.getenv("MIN_BLUR_VARIANCE", "35.0"))
    )
    frame_skip: int = field(default_factory=lambda: int(os.getenv("FRAME_SKIP", "2")))
    recognition_interval: float = field(
        default_factory=lambda: float(os.getenv("RECOGNITION_INTERVAL", "1.5"))
    )
    max_faces_per_frame: int = field(
        default_factory=lambda: int(os.getenv("MAX_FACES_PER_FRAME", "10"))
    )
    save_unrecognized_snapshots: bool = field(
        default_factory=lambda: _parse_bool(os.getenv("SAVE_UNRECOGNIZED_SNAPSHOTS"), True)
    )
    snapshot_local_dir: str = field(
        default_factory=lambda: os.getenv(
            "SNAPSHOT_LOCAL_DIR", str(ROOT_DIR / "logs" / "snapshots")
        )
    )
    object_detector_backend: str = field(
        default_factory=lambda: os.getenv("OBJECT_DETECTOR_BACKEND", "yolo").lower()
    )
    yolo_cfg_path: str = field(
        default_factory=lambda: os.getenv(
            "YOLO_CFG_PATH",
            str(ROOT_DIR / "ai" / "models" / "yolov4-tiny.cfg"),
        )
    )
    yolo_weights_path: str = field(
        default_factory=lambda: os.getenv(
            "YOLO_WEIGHTS_PATH",
            str(ROOT_DIR / "ai" / "models" / "yolov4-tiny.weights"),
        )
    )
    yolo_names_path: str = field(
        default_factory=lambda: os.getenv(
            "YOLO_NAMES_PATH",
            str(ROOT_DIR / "ai" / "models" / "coco.names"),
        )
    )
    yolo_confidence_threshold: float = field(
        default_factory=lambda: float(os.getenv("YOLO_CONFIDENCE_THRESHOLD", "0.35"))
    )
    object_detection_model: str = field(
        default_factory=lambda: os.getenv(
            "OBJECT_DETECTION_MODEL", "google/owlvit-base-patch32"
        )
    )
    object_detection_threshold: float = field(
        default_factory=lambda: float(os.getenv("OBJECT_DETECTION_THRESHOLD", "0.14"))
    )
    object_detection_interval: float = field(
        default_factory=lambda: float(os.getenv("OBJECT_DETECTION_INTERVAL", "2.0"))
    )
    object_detection_labels: List[str] = field(
        default_factory=lambda: _parse_csv(
            os.getenv("OBJECT_DETECTION_LABELS"),
            [
                "pen",
                "pencil",
                "book",
                "notebook",
                "cloth",
                "shirt",
                "backpack",
                "laptop",
                "cell phone",
                "water bottle",
                "glasses",
                "id card",
                "watch",
                "headphones",
                "scissors",
                "cup",
                "keys",
            ],
        )
    )

    @property
    def is_development(self) -> bool:
        return self.app_env in {"development", "dev", "local", "testing", "test"}

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
