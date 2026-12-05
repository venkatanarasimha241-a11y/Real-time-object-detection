"""Authorized student & faculty biometric registration and management APIs."""

from __future__ import annotations

from typing import Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.dependencies import (
    assert_department_access,
    require_roles,
    sanitize_person_record,
)
from backend.models.domain import UserRole
from backend.repositories.department_repository import DepartmentRepository
from backend.repositories.person_repository import PersonRepository
from backend.schemas.person import (
    PersonCreate,
    PersonListResponse,
    PersonPublic,
    PersonRegisterResponse,
    PersonUpdate,
)
from backend.services.embedding_service import get_embedding_service
from backend.services.matching_service import get_matching_service
from backend.utils.logger import emit_audit_event

router = APIRouter(prefix="/api/persons", tags=["Persons"])


@router.post("", response_model=PersonRegisterResponse, status_code=status.HTTP_201_CREATED)
async def register_person(
    payload: PersonCreate,
    current_user: Dict = Depends(require_roles(UserRole.SUPER_ADMIN, UserRole.DEPARTMENT_ADMIN)),
) -> PersonRegisterResponse:
    """Register an authorized student or faculty member and store averaged face embedding."""
    if not payload.consent_confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authorized biometric enrollment consent confirmation is required.",
        )

    assert_department_access(current_user, payload.department_id)

    dept = DepartmentRepository().get_by_id(payload.department_id)
    if not dept:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Department '{payload.department_id}' not found.",
        )

    person_repo = PersonRepository()
    college_id = payload.college_id.strip().upper()
    if person_repo.get_by_college_id(college_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Duplicate registration blocked: College ID '{college_id}' is already registered.",
        )

    clean_email = payload.email.strip().lower() if payload.email else None
    clean_phone = payload.phone_number.strip() if payload.phone_number else None
    existing_all = person_repo.list_all(order_by=None)
    for existing_person in existing_all:
        if clean_email and str(existing_person.get("email") or "").strip().lower() == clean_email:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Duplicate registration blocked: Email '{clean_email}' is already registered.",
            )
        if clean_phone and str(existing_person.get("phone_number") or "").strip() == clean_phone:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Duplicate registration blocked: Phone number '{clean_phone}' is already registered.",
            )

    embedding_service = get_embedding_service()
    try:
        emb_result = embedding_service.process_enrollment_images(payload.face_images)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    # Prevent enrolling the same person's face under a duplicate College ID
    import numpy as np
    from backend.models.domain import MatchStatus

    probe_vec = np.asarray(emb_result.embedding, dtype=np.float32)
    decision, matched_meta = get_matching_service().match(probe_vec)
    if decision.match_status == MatchStatus.MATCHED and matched_meta:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Duplicate face detected: matches already registered person "
                f"{matched_meta.get('name')} ({matched_meta.get('college_id')})."
            ),
        )

    created = person_repo.create(
        {
            "college_id": college_id,
            "name": payload.name.strip(),
            "email": clean_email,
            "phone_number": clean_phone,
            "role": payload.role.value,
            "department_id": payload.department_id,
            "status": payload.status.value,
            "embedding": emb_result.embedding,
            "embedding_samples": emb_result.images_accepted,
            "consent_confirmed": payload.consent_confirmed,
        }
    )
    get_matching_service().invalidate_cache()

    emit_audit_event(
        actor=str(current_user["id"]),
        action="PERSON_REGISTER",
        resource_id=str(created["id"]),
        status="SUCCESS",
        metadata={
            "college_id": college_id,
            "department_id": payload.department_id,
            "samples_accepted": emb_result.images_accepted,
        },
    )

    return PersonRegisterResponse(
        person=PersonPublic(**sanitize_person_record(created, {dept["id"]: dept})),
        images_accepted=emb_result.images_accepted,
        images_rejected=emb_result.images_rejected,
        quality_notes=emb_result.quality_notes,
    )


@router.get("", response_model=PersonListResponse)
async def list_persons(
    department_id: Optional[str] = Query(default=None),
    role: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: Dict = Depends(require_roles(UserRole.SUPER_ADMIN, UserRole.DEPARTMENT_ADMIN)),
) -> PersonListResponse:
    """List registered persons without ever exposing biometric embeddings."""
    scoped_dept = assert_department_access(current_user, department_id)
    filters: Dict[str, object] = {}
    if scoped_dept:
        filters["department_id"] = scoped_dept
    if role:
        filters["role"] = role
    if status_filter:
        filters["status"] = status_filter

    person_repo = PersonRepository()
    all_items = person_repo.list_all(filters=filters or None, order_by="created_at", descending=True)

    if search:
        needle = search.strip().lower()
        all_items = [
            p
            for p in all_items
            if needle in str(p.get("name", "")).lower()
            or needle in str(p.get("college_id", "")).lower()
        ]

    total = len(all_items)
    paged = all_items[offset : offset + limit]
    dept_map = {d["id"]: d for d in DepartmentRepository().list_all(order_by=None)}
    public_items = [PersonPublic(**sanitize_person_record(p, dept_map)) for p in paged]

    return PersonListResponse(items=public_items, total=total, limit=limit, offset=offset)


@router.get("/{person_id}", response_model=PersonPublic)
async def get_person(
    person_id: str,
    current_user: Dict = Depends(require_roles(UserRole.SUPER_ADMIN, UserRole.DEPARTMENT_ADMIN)),
) -> PersonPublic:
    """Get a single registered person's metadata (embeddings stripped)."""
    person = PersonRepository().get_by_id(person_id)
    if not person:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Person not found.")

    assert_department_access(current_user, person.get("department_id"))
    return PersonPublic(**sanitize_person_record(person))


@router.put("/{person_id}", response_model=PersonPublic)
async def update_person(
    person_id: str,
    payload: PersonUpdate,
    current_user: Dict = Depends(require_roles(UserRole.SUPER_ADMIN, UserRole.DEPARTMENT_ADMIN)),
) -> PersonPublic:
    """Update a registered person's profile, status, department, or re-enroll face images."""
    person_repo = PersonRepository()
    existing = person_repo.get_by_id(person_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Person not found.")

    assert_department_access(current_user, existing.get("department_id"))
    if payload.department_id:
        assert_department_access(current_user, payload.department_id)
        if not DepartmentRepository().get_by_id(payload.department_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")

    patch: Dict[str, object] = {}
    if payload.name is not None:
        patch["name"] = payload.name.strip()
    if payload.email is not None:
        patch["email"] = payload.email.strip().lower() or None
    if payload.phone_number is not None:
        patch["phone_number"] = payload.phone_number.strip() or None
    if payload.role is not None:
        patch["role"] = payload.role.value
    if payload.department_id is not None:
        patch["department_id"] = payload.department_id
    if payload.status is not None:
        patch["status"] = payload.status.value

    if payload.face_images:
        try:
            emb_res = get_embedding_service().process_enrollment_images(payload.face_images)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        patch["embedding"] = emb_res.embedding
        patch["embedding_samples"] = emb_res.images_accepted

    updated = person_repo.update(person_id, patch)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Person not found.")

    get_matching_service().invalidate_cache()
    emit_audit_event(
        actor=str(current_user["id"]),
        action="PERSON_UPDATE",
        resource_id=person_id,
        status="SUCCESS",
    )
    return PersonPublic(**sanitize_person_record(updated))


@router.delete("/{person_id}")
async def delete_person(
    person_id: str,
    current_user: Dict = Depends(require_roles(UserRole.SUPER_ADMIN, UserRole.DEPARTMENT_ADMIN)),
) -> Dict[str, str]:
    """Delete a person and purge their stored biometric embedding (data retention compliance)."""
    person_repo = PersonRepository()
    existing = person_repo.get_by_id(person_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Person not found.")

    assert_department_access(current_user, existing.get("department_id"))
    deleted = person_repo.delete(person_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Person not found.")

    get_matching_service().invalidate_cache()
    emit_audit_event(
        actor=str(current_user["id"]),
        action="PERSON_DELETE",
        resource_id=person_id,
        status="SUCCESS",
    )
    return {"message": "Person and biometric embedding permanently deleted."}
