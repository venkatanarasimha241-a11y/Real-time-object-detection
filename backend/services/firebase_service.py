"""Centralized Firebase Admin SDK service (Firestore, Storage, Auth).

All direct Firebase SDK calls are isolated here so repositories and business
services remain decoupled and cleanly testable.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Any, Dict, Optional

import firebase_admin
from firebase_admin import auth as fb_auth
from firebase_admin import credentials, firestore, storage

from backend.config import Settings, get_settings
from backend.firebase_config import FirebaseConfig, load_firebase_config
from backend.utils.logger import get_app_logger

logger = get_app_logger("smart_campus.firebase")


class FirebaseService:
    """Manages Firebase app lifecycle, Firestore client, Storage bucket, and Auth."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or get_settings()
        self._fb_config: FirebaseConfig = load_firebase_config(self._settings)
        self._app: Optional[firebase_admin.App] = None
        self._db: Any = None
        self._bucket: Any = None
        self._initialized: bool = False
        self._init_error: Optional[str] = None

    @property
    def is_available(self) -> bool:
        return self._initialized and self._db is not None

    @property
    def mode(self) -> str:
        if self.is_available:
            return "firebase_emulator" if self._fb_config.emulator_host else "firebase"
        return "memory"

    @property
    def init_error(self) -> Optional[str]:
        return self._init_error

    @property
    def firestore_client(self) -> Any:
        if not self._initialized:
            self.initialize()
        return self._db

    @property
    def storage_bucket(self) -> Any:
        if not self._initialized:
            self.initialize()
        return self._bucket

    def initialize(self) -> bool:
        """Initialize Firebase Admin SDK safely according to DATA_BACKEND mode."""
        if self._initialized:
            return self.is_available

        backend_mode = self._settings.data_backend
        if backend_mode == "memory":
            self._init_error = "DATA_BACKEND=memory configured."
            logger.info("Firebase skipped: DATA_BACKEND=memory")
            return False

        if not self._fb_config.is_configured:
            msg = "Firebase credentials not configured; using in-memory repository backend."
            self._init_error = msg
            if backend_mode == "firebase":
                logger.error(msg)
                raise RuntimeError(msg)
            logger.info(msg)
            return False

        try:
            if self._fb_config.emulator_host:
                os.environ["FIRESTORE_EMULATOR_HOST"] = self._fb_config.emulator_host

            if firebase_admin._apps:
                self._app = firebase_admin.get_app()
            else:
                options: Dict[str, Any] = {}
                if self._fb_config.project_id:
                    options["projectId"] = self._fb_config.project_id
                if self._fb_config.storage_bucket:
                    options["storageBucket"] = self._fb_config.storage_bucket

                if self._fb_config.has_service_account_file and self._fb_config.credentials_path:
                    cred = credentials.Certificate(str(self._fb_config.credentials_path))
                    self._app = firebase_admin.initialize_app(cred, options or None)
                elif self._fb_config.has_inline_credentials:
                    cred = credentials.Certificate(self._fb_config.to_service_account_dict())
                    self._app = firebase_admin.initialize_app(cred, options or None)
                else:
                    # Emulator or Application Default Credentials
                    self._app = firebase_admin.initialize_app(options=options or None)

            self._db = firestore.client(app=self._app)
            if self._fb_config.storage_bucket and not self._fb_config.emulator_host:
                self._bucket = storage.bucket(app=self._app)
            self._initialized = True
            self._init_error = None
            logger.info("Firebase initialized successfully in mode=%s", self.mode)
            return True
        except Exception as exc:
            self._init_error = str(exc)
            self._initialized = False
            self._db = None
            self._bucket = None
            logger.warning("Firebase initialization failed: %s", exc)
            if backend_mode == "firebase":
                raise
            return False

    def verify_id_token(self, id_token: str) -> Optional[Dict[str, Any]]:
        """Verify a Firebase client ID token using Firebase Auth."""
        if not self.is_available:
            return None
        try:
            return fb_auth.verify_id_token(id_token, app=self._app)
        except Exception as exc:
            logger.warning("Firebase ID token verification failed: %s", exc)
            return None

    def upload_snapshot(self, blob_path: str, image_bytes: bytes, content_type: str = "image/jpeg") -> Optional[str]:
        """Upload an alert snapshot to Firebase Storage if configured."""
        if not self._bucket:
            return None
        try:
            blob = self._bucket.blob(blob_path)
            blob.upload_from_string(image_bytes, content_type=content_type)
            return f"gs://{self._bucket.name}/{blob_path}"
        except Exception as exc:
            logger.warning("Failed to upload snapshot to Firebase Storage: %s", exc)
            return None

    def health_check(self) -> Dict[str, Any]:
        """Return connectivity and status metadata without exposing secrets."""
        if not self._initialized and self._settings.data_backend != "memory":
            self.initialize()
        return {
            "mode": self.mode,
            "connected": self.is_available,
            "project_id_configured": bool(self._fb_config.project_id),
            "storage_configured": bool(self._bucket is not None),
            "detail": self._init_error or "Connected",
        }


@lru_cache(maxsize=1)
def get_firebase_service() -> FirebaseService:
    """Return singleton FirebaseService instance."""
    service = FirebaseService()
    if service._settings.data_backend != "memory":
        service.initialize()
    return service
