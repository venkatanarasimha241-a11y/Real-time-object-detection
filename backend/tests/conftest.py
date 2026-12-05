"""Shared pytest fixtures for backend, AI pipeline, and RBAC tests."""

from __future__ import annotations

import asyncio
import base64
import os
from typing import Any, Dict

import cv2
import httpx
import numpy as np
import pytest

os.environ["APP_ENV"] = "testing"
os.environ["DATA_BACKEND"] = "memory"

from backend.config import get_settings
from backend.main import create_app
from backend.repositories.base import reset_memory_store
from backend.services.camera_service import get_camera_service
from backend.services.embedding_service import get_embedding_service
from backend.services.face_detection_service import get_face_detection_service
from backend.services.firebase_service import get_firebase_service
from backend.services.matching_service import get_matching_service
from backend.services.notification_service import get_notification_service
from backend.services.object_detection_service import get_object_detection_service
from backend.services.routing_service import get_routing_service
from backend.services.seed_service import ensure_seed_data
from scripts.generate_demo_dataset import create_synthetic_portrait


def encode_image_to_data_url(image: np.ndarray) -> str:
    ok, buf = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    assert ok
    b64 = base64.b64encode(buf.tobytes()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


@pytest.fixture(autouse=True)
def reset_state():
    """Reset caches and in-memory store before each test for isolation."""
    get_settings.cache_clear()
    get_firebase_service.cache_clear()
    get_face_detection_service.cache_clear()
    get_embedding_service.cache_clear()
    get_matching_service.cache_clear()
    get_notification_service.cache_clear()
    get_object_detection_service.cache_clear()
    get_routing_service.cache_clear()
    get_camera_service.cache_clear()
    reset_memory_store()
    ensure_seed_data(force_demo=True)
    yield
    reset_memory_store()


class SyncASGIClient:
    """Version-independent synchronous wrapper around httpx.ASGITransport."""

    def __init__(self, app: Any) -> None:
        self._app = app

    def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        async def _send() -> httpx.Response:
            transport = httpx.ASGITransport(app=self._app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as ac:
                return await ac.request(method, url, **kwargs)

        return asyncio.run(_send())

    def get(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def put(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("PUT", url, **kwargs)

    def patch(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("PATCH", url, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("DELETE", url, **kwargs)


@pytest.fixture()
def client() -> SyncASGIClient:
    app = create_app()
    return SyncASGIClient(app)


def get_auth_headers(client: SyncASGIClient, email: str, password: str) -> Dict[str, str]:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def sample_face_data_url() -> str:
    img = create_synthetic_portrait(11, "TEST-FACE-A", (175, 196, 224))
    return encode_image_to_data_url(img)


@pytest.fixture()
def sample_blank_data_url() -> str:
    blank = np.full((320, 320, 3), 240, dtype=np.uint8)
    return encode_image_to_data_url(blank)
