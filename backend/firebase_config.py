"""Firebase Admin SDK configuration loader.

Never hardcodes credentials. Reads service account path or environment variables.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

from backend.config import ROOT_DIR, Settings, get_settings


@dataclass(frozen=True)
class FirebaseConfig:
    """Normalized Firebase Admin configuration."""

    project_id: str
    client_email: str
    private_key: str
    storage_bucket: str
    credentials_path: Optional[Path]
    emulator_host: Optional[str]

    @property
    def has_service_account_file(self) -> bool:
        return bool(self.credentials_path and self.credentials_path.is_file())

    @property
    def has_inline_credentials(self) -> bool:
        if not (self.project_id and self.client_email and self.private_key):
            return False
        placeholder_markers = (
            "your-firebase-project-id",
            "YOUR_PRIVATE_KEY_HERE",
            "xxxxx",
        )
        combined = f"{self.project_id} {self.client_email} {self.private_key}"
        return not any(marker in combined for marker in placeholder_markers)

    @property
    def is_configured(self) -> bool:
        return bool(
            self.emulator_host
            or self.has_service_account_file
            or self.has_inline_credentials
        )

    def to_service_account_dict(self) -> Dict[str, Any]:
        """Build a service-account dict for firebase_admin.credentials.Certificate."""
        normalized_key = self.private_key.replace("\\n", "\n")
        return {
            "type": "service_account",
            "project_id": self.project_id,
            "client_email": self.client_email,
            "private_key": normalized_key,
            "token_uri": "https://oauth2.googleapis.com/token",
        }


def load_firebase_config(settings: Optional[Settings] = None) -> FirebaseConfig:
    """Construct FirebaseConfig from environment settings."""
    cfg = settings or get_settings()
    cred_path: Optional[Path] = None
    if cfg.firebase_credentials_path:
        candidate = Path(cfg.firebase_credentials_path)
        if not candidate.is_absolute():
            candidate = ROOT_DIR / candidate
        cred_path = candidate

    return FirebaseConfig(
        project_id=cfg.firebase_project_id.strip(),
        client_email=cfg.firebase_client_email.strip(),
        private_key=cfg.firebase_private_key.strip(),
        storage_bucket=cfg.firebase_storage_bucket.strip(),
        credentials_path=cred_path,
        emulator_host=cfg.firestore_emulator_host.strip() or None,
    )
