"""Authentication and user schemas."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from backend.models.domain import UserRole


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=4, max_length=128)


class FirebaseLoginRequest(BaseModel):
    id_token: str = Field(..., min_length=20)


class UserPublic(BaseModel):
    id: str
    email: str
    name: str
    role: UserRole
    department_id: Optional[str] = None
    department_code: Optional[str] = None
    status: str = "ACTIVE"
    created_at: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserPublic


class UserCreate(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)
    name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)
    role: UserRole
    department_id: Optional[str] = None
