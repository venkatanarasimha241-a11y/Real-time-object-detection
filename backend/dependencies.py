"""FastAPI authentication and Role-Based Access Control (RBAC) dependencies."""

from __future__ import annotations

from typing import Any, Callable, Dict, Iterable, Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.models.domain import UserRole
from backend.repositories.department_repository import DepartmentRepository
from backend.repositories.system_repositories import UserRepository
from backend.utils.security import decode_access_token

_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
) -> Dict[str, Any]:
    """Authenticate Bearer JWT and return the active user record."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session token expired. Please log in again.",
        ) from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed authentication token.",
        )

    user = UserRepository().get_by_id(str(user_id))
    if not user or user.get("status") != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or no longer exists.",
        )

    dept_code: Optional[str] = None
    if user.get("department_id"):
        dept = DepartmentRepository().get_by_id(user["department_id"])
        if dept:
            dept_code = dept.get("code")

    return {
        "id": user["id"],
        "email": user["email"],
        "name": user["name"],
        "role": user["role"],
        "department_id": user.get("department_id"),
        "department_code": dept_code,
        "status": user.get("status", "ACTIVE"),
        "created_at": user.get("created_at", ""),
    }


def require_roles(*allowed_roles: UserRole) -> Callable[[Dict[str, Any]], Dict[str, Any]]:
    """Dependency factory enforcing one of the allowed RBAC roles."""
    allowed_values = {r.value for r in allowed_roles}

    def _checker(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        if current_user.get("role") not in allowed_values:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )
        return current_user

    return _checker


def assert_department_access(
    current_user: Dict[str, Any],
    requested_department_id: Optional[str],
) -> Optional[str]:
    """Enforce department scoping for DEPARTMENT_ADMIN users."""
    if current_user.get("role") == UserRole.DEPARTMENT_ADMIN.value:
        user_dept = current_user.get("department_id")
        if not user_dept:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Department admin account is not assigned to a department.",
            )
        if requested_department_id and requested_department_id != user_dept:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: cannot view or modify another department's data.",
            )
        return user_dept
    return requested_department_id


def sanitize_person_record(
    record: Dict[str, Any],
    dept_map: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Strip sensitive biometric embeddings before returning person data to API clients."""
    dept_id = str(record.get("department_id", ""))
    dept = dept_map.get(dept_id) if dept_map else None
    if dept is None and dept_id:
        dept = DepartmentRepository().get_by_id(dept_id)

    return {
        "id": str(record["id"]),
        "college_id": str(record["college_id"]),
        "name": str(record["name"]),
        "email": record.get("email"),
        "phone_number": record.get("phone_number"),
        "role": record["role"],
        "department_id": dept_id,
        "department_name": dept.get("name") if dept else None,
        "department_code": dept.get("code") if dept else None,
        "status": record["status"],
        "has_embedding": bool(record.get("embedding")),
        "embedding_samples": int(record.get("embedding_samples", 1)),
        "consent_confirmed": bool(record.get("consent_confirmed", True)),
        "created_at": str(record.get("created_at", "")),
        "updated_at": str(record.get("updated_at", "")),
    }


def check_roles_in(user: Dict[str, Any], roles: Iterable[UserRole]) -> bool:
    return user.get("role") in {r.value for r in roles}
