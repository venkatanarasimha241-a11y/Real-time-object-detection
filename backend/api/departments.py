"""Department configuration and lookup APIs."""

from __future__ import annotations

from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, status

from backend.dependencies import get_current_user, require_roles
from backend.models.domain import UserRole
from backend.repositories.department_repository import DepartmentRepository
from backend.schemas.common import DepartmentCreate, DepartmentPublic
from backend.utils.logger import emit_audit_event

router = APIRouter(prefix="/api/departments", tags=["Departments"])


@router.post("", response_model=DepartmentPublic, status_code=status.HTTP_201_CREATED)
async def create_department(
    payload: DepartmentCreate,
    current_user: Dict = Depends(require_roles(UserRole.SUPER_ADMIN)),
) -> DepartmentPublic:
    """Create a new configurable campus department (Super Admin only)."""
    repo = DepartmentRepository()
    code = payload.code.strip().upper()
    if repo.get_by_code(code):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Department with code '{code}' already exists.",
        )

    created = repo.create(
        {
            "name": payload.name.strip(),
            "code": code,
            "status": payload.status.value,
        },
        doc_id=f"dept-{code.lower()}",
    )
    emit_audit_event(
        actor=str(current_user["id"]),
        action="DEPARTMENT_CREATE",
        resource_id=str(created["id"]),
        status="SUCCESS",
    )
    return DepartmentPublic(**created)


@router.get("", response_model=List[DepartmentPublic])
async def list_departments(
    current_user: Dict = Depends(get_current_user),
) -> List[DepartmentPublic]:
    """List configured campus departments (scoped for Department Admins)."""
    repo = DepartmentRepository()
    items = repo.list_all(order_by="code", descending=False)
    if current_user.get("role") == UserRole.DEPARTMENT_ADMIN.value:
        dept_id = current_user.get("department_id")
        items = [d for d in items if d["id"] == dept_id]
    return [DepartmentPublic(**d) for d in items]


@router.get("/{department_id}", response_model=DepartmentPublic)
async def get_department(
    department_id: str,
    current_user: Dict = Depends(get_current_user),
) -> DepartmentPublic:
    """Retrieve single department metadata."""
    if (
        current_user.get("role") == UserRole.DEPARTMENT_ADMIN.value
        and current_user.get("department_id") != department_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to other department details.",
        )
    dept = DepartmentRepository().get_by_id(department_id)
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")
    return DepartmentPublic(**dept)
