"""Authentication and user management API endpoints."""

from __future__ import annotations

from typing import Dict

from fastapi import APIRouter, Depends, HTTPException, status

from backend.config import get_settings
from backend.dependencies import get_current_user, require_roles
from backend.models.domain import UserRole
from backend.repositories.department_repository import DepartmentRepository
from backend.repositories.system_repositories import UserRepository
from backend.schemas.auth import (
    FirebaseLoginRequest,
    LoginRequest,
    TokenResponse,
    UserCreate,
    UserPublic,
)
from backend.services.firebase_service import get_firebase_service
from backend.utils.logger import emit_audit_event
from backend.utils.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _to_user_public(user: Dict) -> UserPublic:
    dept_code = None
    if user.get("department_id"):
        dept = DepartmentRepository().get_by_id(user["department_id"])
        if dept:
            dept_code = dept.get("code")
    return UserPublic(
        id=str(user["id"]),
        email=str(user["email"]),
        name=str(user["name"]),
        role=UserRole(user["role"]),
        department_id=user.get("department_id"),
        department_code=dept_code,
        status=str(user.get("status", "ACTIVE")),
        created_at=str(user.get("created_at", "")),
    )


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest) -> TokenResponse:
    """Authenticate with email and password and issue a signed JWT."""
    settings = get_settings()
    user_repo = UserRepository()
    user = user_repo.get_by_email(payload.email)
    if not user or not verify_password(payload.password, str(user.get("password_hash", ""))):
        emit_audit_event(
            actor=payload.email.strip().lower(),
            action="AUTH_LOGIN",
            resource_id="session",
            status="FAILED",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if user.get("status") != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled.",
        )

    token = create_access_token(
        subject=str(user["id"]),
        role=str(user["role"]),
        department_id=user.get("department_id"),
        email=str(user["email"]),
    )
    emit_audit_event(
        actor=str(user["id"]),
        action="AUTH_LOGIN",
        resource_id=str(user["id"]),
        status="SUCCESS",
    )
    return TokenResponse(
        access_token=token,
        expires_in=settings.jwt_access_token_expire_minutes * 60,
        user=_to_user_public(user),
    )


@router.post("/firebase-login", response_model=TokenResponse)
async def firebase_login(payload: FirebaseLoginRequest) -> TokenResponse:
    """Exchange a verified Firebase client ID token for a scoped backend RBAC JWT."""
    settings = get_settings()
    fb_service = get_firebase_service()
    decoded = fb_service.verify_id_token(payload.id_token)
    if not decoded or not decoded.get("email"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or unverified Firebase ID token.",
        )

    user = UserRepository().get_by_email(str(decoded["email"]))
    if not user or user.get("status") != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is not provisioned for Smart Campus access.",
        )

    token = create_access_token(
        subject=str(user["id"]),
        role=str(user["role"]),
        department_id=user.get("department_id"),
        email=str(user["email"]),
    )
    emit_audit_event(
        actor=str(user["id"]),
        action="AUTH_FIREBASE_LOGIN",
        resource_id=str(user["id"]),
        status="SUCCESS",
    )
    return TokenResponse(
        access_token=token,
        expires_in=settings.jwt_access_token_expire_minutes * 60,
        user=_to_user_public(user),
    )


@router.post("/logout")
async def logout(current_user: Dict = Depends(get_current_user)) -> Dict[str, str]:
    """Record user logout event (client discards JWT)."""
    emit_audit_event(
        actor=str(current_user["id"]),
        action="AUTH_LOGOUT",
        resource_id=str(current_user["id"]),
        status="SUCCESS",
    )
    return {"message": "Logged out successfully."}


@router.get("/me", response_model=UserPublic)
async def me(current_user: Dict = Depends(get_current_user)) -> UserPublic:
    """Return currently authenticated user profile and role."""
    return UserPublic(**current_user)


@router.post("/users", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate,
    current_user: Dict = Depends(require_roles(UserRole.SUPER_ADMIN)),
) -> UserPublic:
    """Create a new dashboard operator account (Super Admin only)."""
    user_repo = UserRepository()
    email = payload.email.strip().lower()
    if user_repo.get_by_email(email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    if payload.role == UserRole.DEPARTMENT_ADMIN:
        if not payload.department_id or not DepartmentRepository().get_by_id(payload.department_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Department Admin accounts require a valid department_id.",
            )

    created = user_repo.create(
        {
            "email": email,
            "name": payload.name.strip(),
            "role": payload.role.value,
            "department_id": payload.department_id,
            "password_hash": hash_password(payload.password),
            "status": "ACTIVE",
        }
    )
    emit_audit_event(
        actor=str(current_user["id"]),
        action="USER_CREATE",
        resource_id=str(created["id"]),
        status="SUCCESS",
        metadata={"role": payload.role.value},
    )
    return _to_user_public(created)
