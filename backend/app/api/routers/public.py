"""Public test access and submission endpoints."""

import logging
from datetime import UTC, datetime

from fastapi import APIRouter, Request, status

from app.core.config import get_settings
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.rate_limit import limiter
from app.core.time import ensure_utc
from app.crud import result as result_crud
from app.crud import test as test_crud
from app.db.session import AsyncSessionDep
from app.schemas.result import SubmissionCreate, SubmissionResponse
from app.schemas.test import PublicGroupOptionRead, PublicTestRead
from app.services.grading import calculate_submission_outcome
from app.services.schedule import is_group_window_active

router = APIRouter()
logger = logging.getLogger(__name__)
settings = get_settings()


def _build_available_groups(exam) -> list[PublicGroupOptionRead]:
    if getattr(exam, "group", None):
        return [PublicGroupOptionRead(id=exam.group.id, name=exam.group.name)]

    creator_groups = getattr(getattr(exam, "creator", None), "groups", []) or []
    return [PublicGroupOptionRead(id=group.id, name=group.name) for group in creator_groups]


@router.get("/test/{link_uuid}", response_model=PublicTestRead)
@limiter.limit(settings.rate_limit_public_test)
async def get_public_test(
    request: Request,
    link_uuid: str,
    session: AsyncSessionDep,
) -> PublicTestRead:
    """Return an active test without answer keys."""
    exam = await test_crud.get_by_link_uuid(session, link_uuid)
    now = datetime.now(UTC)
    if not exam:
        raise NotFoundException("Test link is invalid or inactive.")

    active_from = ensure_utc(exam.active_from)
    active_until = ensure_utc(exam.active_until)
    if active_from > now or active_until < now:
        raise NotFoundException("Test link is invalid or inactive.")
    if exam.group and not is_group_window_active(exam.group):
        raise NotFoundException("This test link is not active for the group's current schedule.")

    return PublicTestRead.from_model(
        exam,
        max_allowed_violations=settings.max_allowed_violations,
        available_groups=_build_available_groups(exam),
    )


@router.post("/submit/{test_id}", response_model=SubmissionResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.rate_limit_submission)
async def submit_test(
    request: Request,
    test_id: int,
    payload: SubmissionCreate,
    session: AsyncSessionDep,
) -> SubmissionResponse:
    """Submit answers for grading and persist the result."""
    exam = await test_crud.get_by_id(session, test_id)
    now = datetime.now(UTC)
    if not exam:
        raise NotFoundException("Test is unavailable.")

    active_from = ensure_utc(exam.active_from)
    active_until = ensure_utc(exam.active_until)
    if active_from > now or active_until < now:
        raise NotFoundException("Test is unavailable.")
    if exam.group and not is_group_window_active(exam.group):
        raise NotFoundException("This test is not active for the group's current schedule.")

    available_group_ids = {group.id for group in _build_available_groups(exam)}
    student_group_id = payload.student_group_id
    if available_group_ids:
        if student_group_id is None and exam.group_id is not None:
            student_group_id = exam.group_id
        if student_group_id is None:
            raise BadRequestException("A student group must be selected before starting the test.")
        if student_group_id not in available_group_ids:
            raise BadRequestException("Selected student group is not valid for this test.")

    score, status_value = calculate_submission_outcome(
        questions=exam.questions_json,
        answers=payload.answers,
        violations=payload.violations,
        max_allowed_violations=settings.max_allowed_violations,
        passing_score_percent=settings.passing_score_percent,
    )

    result = await result_crud.create(
        session,
        test_id=exam.id,
        student_name=payload.student_name,
        student_group_id=student_group_id,
        score=score,
        violations=payload.violations,
        answers_json=payload.answers,
        status=status_value,
    )
    logger.info(
        "Exam submitted",
        extra={"test_id": exam.id, "student_name": payload.student_name, "status": status_value},
    )
    return SubmissionResponse.model_validate(result)
