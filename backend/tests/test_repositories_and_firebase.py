"""Tests for repository abstraction and Firebase configuration loading."""

from __future__ import annotations

from backend.config import Settings
from backend.firebase_config import load_firebase_config
from backend.repositories.department_repository import DepartmentRepository
from backend.repositories.person_repository import PersonRepository
from backend.services.firebase_service import FirebaseService


def test_firebase_config_ignores_placeholders() -> None:
    cfg = load_firebase_config(
        Settings(
            firebase_credentials_path="",
            firebase_project_id="your-firebase-project-id",
            firebase_client_email="firebase-adminsdk-xxxxx@your-firebase-project-id.iam.gserviceaccount.com",
            firebase_private_key="-----BEGIN PRIVATE KEY-----\nYOUR_PRIVATE_KEY_HERE\n-----END PRIVATE KEY-----\n",
        )
    )
    assert not cfg.is_configured

    fb = FirebaseService(
        Settings(
            data_backend="auto",
            firebase_credentials_path="",
            firebase_project_id="",
            firebase_client_email="",
            firebase_private_key="",
        )
    )
    assert fb.initialize() is False
    assert fb.mode == "memory"


def test_repositories_crud_and_pagination() -> None:
    dept_repo = DepartmentRepository()
    created = dept_repo.create({"name": "Artificial Intelligence", "code": "AI", "status": "ACTIVE"})
    fetched = dept_repo.get_by_code("AI")
    assert fetched is not None
    assert fetched["id"] == created["id"]

    person_repo = PersonRepository()
    p = person_repo.create(
        {
            "college_id": "TEST-AI-100",
            "name": "Test Student",
            "role": "Student",
            "department_id": created["id"],
            "status": "ACTIVE",
            "embedding": [0.1] * 128,
        }
    )
    assert person_repo.get_by_college_id("test-ai-100") is not None
    items, total = person_repo.list_paginated(filters={"department_id": created["id"]}, limit=10)
    assert total == 1
    assert items[0]["id"] == p["id"]
    assert person_repo.delete(p["id"]) is True
    assert person_repo.get_by_id(p["id"]) is None
