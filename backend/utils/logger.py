"""Structured application and audit logging utilities.

Application logs and audit logs are strictly separated so security/biometric
audit trails maintain the required structured JSON schema.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from backend.config import ROOT_DIR, get_settings


def _ensure_log_dir() -> Path:
    log_dir = ROOT_DIR / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir


class JsonAuditFormatter(logging.Formatter):
    """Formats audit records into strict JSON matching global audit requirements."""

    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "actor": getattr(record, "actor", "system"),
            "action": getattr(record, "action", record.getMessage()),
            "resource_id": getattr(record, "resource_id", ""),
            "status": getattr(record, "status", "SUCCESS"),
        }
        metadata = getattr(record, "metadata", None)
        if metadata is not None:
            payload["metadata"] = metadata
        return json.dumps(payload, default=str)


def get_app_logger(name: str = "smart_campus") -> logging.Logger:
    """Return configured application logger."""
    settings = get_settings()
    logger = logging.getLogger(name)
    if not logger.handlers:
        level = getattr(logging, settings.log_level, logging.INFO)
        logger.setLevel(level)
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        logger.addHandler(stream_handler)
        logger.propagate = False
    return logger


def get_audit_logger() -> logging.Logger:
    """Return dedicated structured JSON audit logger."""
    logger = logging.getLogger("smart_campus.audit")
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        log_dir = _ensure_log_dir()
        file_handler = logging.FileHandler(log_dir / "audit.log", encoding="utf-8")
        file_handler.setFormatter(JsonAuditFormatter())
        logger.addHandler(file_handler)
        logger.propagate = False
    return logger


def emit_audit_event(
    actor: str,
    action: str,
    resource_id: str,
    status: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Emit a structured audit log entry and return the serialized dict."""
    audit_logger = get_audit_logger()
    extra = {
        "actor": actor,
        "action": action,
        "resource_id": resource_id,
        "status": status,
        "metadata": metadata or {},
    }
    audit_logger.info(action, extra=extra)
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "actor": actor,
        "action": action,
        "resource_id": resource_id,
        "status": status,
        "metadata": metadata or {},
    }
