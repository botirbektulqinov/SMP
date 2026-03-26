"""Teacher test management endpoints."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile, status

from app.api.deps import require_teacher
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.time import ensure_utc
from app.crud import group as group_crud
from app.crud import test as test_crud
from app.db.session import AsyncSessionDep
from app.models.user import User, UserRole
from app.schemas.test import ImportedTestPreview, TestCreate, TestRead, TestUpdate
from app.services.importer import import_questions_from_file

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("", response_model=list[TestRead])
async def list_tests(
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> list[TestRead]:
    """List tests created by the current teacher."""
    items = (
        await test_crud.list_all(session)
        if current_user.role == UserRole.admin
        else await test_crud.list_by_owner(session, owner_id=current_user.id)
    )
    return [TestRead.from_model(item) for item in items]


@router.post("", response_model=TestRead, status_code=status.HTTP_201_CREATED)
async def create_test(
    payload: TestCreate,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> TestRead:
    """Create a new test and generate its access link."""
    if payload.group_id is not None:
        group = (
            await group_crud.get_by_id(session, payload.group_id)
            if current_user.role == UserRole.admin
            else await group_crud.get_by_id_and_owner(
                session,
                group_id=payload.group_id,
                owner_id=current_user.id,
            )
        )
        if not group:
            raise BadRequestException("Selected group was not found for this teacher.")

    exam = await test_crud.create(session, payload=payload, creator_id=current_user.id)
    logger.info("Test created", extra={"test_id": exam.id, "creator_id": current_user.id})
    return TestRead.from_model(exam)


@router.post("/import", response_model=ImportedTestPreview)
async def import_test_questions(
    _current_user: Annotated[User, Depends(require_teacher)],
    file: UploadFile = File(...),
) -> ImportedTestPreview:
    """Parse questions from an uploaded TXT, DOCX, or PDF file."""
    if file.filename is None:
        raise BadRequestException("A file name is required for imports.")
    return await import_questions_from_file(file)


@router.get("/{test_id}", response_model=TestRead)
async def get_test(
    test_id: int,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> TestRead:
    """Fetch a specific test owned by the current teacher."""
    exam = (
        await test_crud.get_by_id(session, test_id)
        if current_user.role == UserRole.admin
        else await test_crud.get_by_id_and_owner(session, test_id=test_id, owner_id=current_user.id)
    )
    if not exam:
        raise NotFoundException("Test not found.")
    return TestRead.from_model(exam)


@router.put("/{test_id}", response_model=TestRead)
async def update_test(
    test_id: int,
    payload: TestUpdate,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> TestRead:
    """Update a teacher-owned test."""
    exam = (
        await test_crud.get_by_id(session, test_id)
        if current_user.role == UserRole.admin
        else await test_crud.get_by_id_and_owner(session, test_id=test_id, owner_id=current_user.id)
    )
    if not exam:
        raise NotFoundException("Test not found.")

    next_active_from = payload.active_from or exam.active_from
    next_active_until = payload.active_until or exam.active_until
    if ensure_utc(next_active_from) >= ensure_utc(next_active_until):
        raise BadRequestException("active_until must be after active_from.")

    if payload.group_id is not None:
        group = (
            await group_crud.get_by_id(session, payload.group_id)
            if current_user.role == UserRole.admin
            else await group_crud.get_by_id_and_owner(
                session,
                group_id=payload.group_id,
                owner_id=current_user.id,
            )
        )
        if not group:
            raise BadRequestException("Selected group was not found for this teacher.")

    updated = await test_crud.update(session, exam=exam, payload=payload)
    logger.info("Test updated", extra={"test_id": updated.id, "creator_id": current_user.id})
    return TestRead.from_model(updated)


@router.delete("/{test_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_test(
    test_id: int,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> None:
    """Delete a teacher-owned test."""
    exam = (
        await test_crud.get_by_id(session, test_id)
        if current_user.role == UserRole.admin
        else await test_crud.get_by_id_and_owner(session, test_id=test_id, owner_id=current_user.id)
    )
    if not exam:
        raise NotFoundException("Test not found.")

    await test_crud.delete(session, exam=exam)
    logger.info("Test deleted", extra={"test_id": test_id, "creator_id": current_user.id})
