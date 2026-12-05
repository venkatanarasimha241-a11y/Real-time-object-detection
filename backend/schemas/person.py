"""Person registration and profile schemas.

Privacy invariant: PersonPublic NEVER exposes biometric embeddings.
"""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field

from backend.models.domain import PersonRole, PersonStatus


class PersonCreate(BaseModel):
    college_id: str = Field(..., min_length=2, max_length=64)
    name: str = Field(..., min_length=2, max_length=120)
    email: Optional[str] = Field(default=None, max_length=254)
    phone_number: Optional[str] = Field(default=None, max_length=32)
    role: PersonRole
    department_id: str = Field(..., min_length=1, max_length=64)
    status: PersonStatus = PersonStatus.ACTIVE
    face_images: List[str] = Field(
        ...,
        min_length=1,
        max_length=10,
        description="List of base64-encoded face images (data URL or raw base64).",
    )
    consent_confirmed: bool = Field(
        default=True,
        description="Explicit authorization/consent record for biometric enrollment.",
    )


class PersonUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    email: Optional[str] = Field(default=None, max_length=254)
    phone_number: Optional[str] = Field(default=None, max_length=32)
    role: Optional[PersonRole] = None
    department_id: Optional[str] = Field(default=None, min_length=1, max_length=64)
    status: Optional[PersonStatus] = None
    face_images: Optional[List[str]] = Field(default=None, min_length=1, max_length=10)


class PersonPublic(BaseModel):
    id: str
    college_id: str
    name: str
    email: Optional[str] = None
    phone_number: Optional[str] = None
    role: PersonRole
    department_id: str
    department_name: Optional[str] = None
    department_code: Optional[str] = None
    status: PersonStatus
    has_embedding: bool = True
    embedding_samples: int = 1
    consent_confirmed: bool = True
    created_at: str
    updated_at: str


class PersonListResponse(BaseModel):
    items: List[PersonPublic]
    total: int
    limit: int
    offset: int


class PersonRegisterResponse(BaseModel):
    person: PersonPublic
    images_accepted: int
    images_rejected: int
    quality_notes: List[str] = Field(default_factory=list)
