"""Coding challenge endpoints."""

import logging
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.api.deps import require_teacher
from app.core.config import get_settings
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.rate_limit import limiter
from app.core.time import ensure_utc
from app.crud import coding as coding_crud
from app.crud import group as group_crud
from app.db.session import AsyncSessionDep
from app.models.user import User, UserRole
from app.schemas.coding import (
    CodingChallengeCreate,
    CodingExecutionRead,
    CodingChallengeRead,
    CodingStudentDashboardRead,
    CodingStudentSummaryRead,
    CodingChallengeUpdate,
    CodingSubmissionCreate,
    CodingSubmissionRead,
    PublicCodingChallengeRead,
    PublicGroupOptionRead,
)
from app.services.code_runner import evaluate_python_submission
from app.services.analytics import build_coding_student_dashboard, build_coding_student_summaries
from app.services.schedule import is_group_window_active

router = APIRouter()
logger = logging.getLogger(__name__)
settings = get_settings()


def _build_available_groups(challenge) -> list[PublicGroupOptionRead]:
    if getattr(challenge, "group", None):
        return [PublicGroupOptionRead(id=challenge.group.id, name=challenge.group.name)]

    creator_groups = getattr(getattr(challenge, "creator", None), "groups", []) or []
    return [PublicGroupOptionRead(id=group.id, name=group.name) for group in creator_groups]


def _validate_active_window(challenge) -> None:
    now = datetime.now(UTC)
    active_from = ensure_utc(challenge.active_from)
    active_until = ensure_utc(challenge.active_until)
    if active_from > now or active_until < now:
        raise NotFoundException("Coding challenge is unavailable.")
    if challenge.group and not is_group_window_active(challenge.group):
        raise NotFoundException("This coding challenge is not active for the group's current schedule.")


def _resolve_student_group_id(challenge, requested_group_id: int | None) -> int | None:
    available_group_ids = {group.id for group in _build_available_groups(challenge)}
    student_group_id = requested_group_id

    if available_group_ids:
        if student_group_id is None and challenge.group_id is not None:
            student_group_id = challenge.group_id
        if student_group_id is None:
            raise BadRequestException("A student group must be selected before starting the challenge.")
        if student_group_id not in available_group_ids:
            raise BadRequestException("Selected student group is not valid for this challenge.")

    return student_group_id


def _build_execution_response(case_results) -> CodingExecutionRead:
    passed_count = sum(1 for item in case_results if item.passed)
    total_count = len(case_results)
    status_value = "pass" if total_count and passed_count == total_count else "fail"
    return CodingExecutionRead(
        passed_count=passed_count,
        total_count=total_count,
        status=status_value,
        results_json=case_results,
    )


def _build_cheat_execution(*, total_count: int) -> CodingExecutionRead:
    return CodingExecutionRead(
        passed_count=0,
        total_count=total_count,
        status="cheat",
        results_json=[],
    )


async def _get_owned_challenge(session, current_user: User, challenge_id: int):
    challenge = (
        await coding_crud.get_challenge_by_id(session, challenge_id)
        if current_user.role == UserRole.admin
        else await coding_crud.get_challenge_by_id_and_owner(session, challenge_id=challenge_id, owner_id=current_user.id)
    )
    if not challenge:
        raise NotFoundException("Coding challenge not found.")
    return challenge


@router.get("/coding-challenges", response_model=list[CodingChallengeRead])
async def list_challenges(
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> list[CodingChallengeRead]:
    """List coding challenges for the current teacher/admin."""
    rows = (
        await coding_crud.list_all_challenges(session)
        if current_user.role == UserRole.admin
        else await coding_crud.list_challenges_by_owner(session, owner_id=current_user.id)
    )
    return [CodingChallengeRead.from_model(item) for item in rows]


@router.post("/coding-challenges", response_model=CodingChallengeRead, status_code=status.HTTP_201_CREATED)
async def create_challenge(
    payload: CodingChallengeCreate,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> CodingChallengeRead:
    """Create a coding challenge."""
    if payload.group_id is not None:
        group = (
            await group_crud.get_by_id(session, payload.group_id)
            if current_user.role == UserRole.admin
            else await group_crud.get_by_id_and_owner(session, group_id=payload.group_id, owner_id=current_user.id)
        )
        if not group:
            raise BadRequestException("Selected group was not found for this teacher.")

    challenge = await coding_crud.create_challenge(session, payload=payload, creator_id=current_user.id)
    logger.info("Coding challenge created", extra={"challenge_id": challenge.id, "creator_id": current_user.id})
    return CodingChallengeRead.from_model(challenge)


@router.get("/coding-challenges/{challenge_id}", response_model=CodingChallengeRead)
async def get_challenge(
    challenge_id: int,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> CodingChallengeRead:
    """Fetch a single coding challenge."""
    challenge = (
        await coding_crud.get_challenge_by_id(session, challenge_id)
        if current_user.role == UserRole.admin
        else await coding_crud.get_challenge_by_id_and_owner(session, challenge_id=challenge_id, owner_id=current_user.id)
    )
    if not challenge:
        raise NotFoundException("Coding challenge not found.")
    return CodingChallengeRead.from_model(challenge)


@router.put("/coding-challenges/{challenge_id}", response_model=CodingChallengeRead)
async def update_challenge(
    challenge_id: int,
    payload: CodingChallengeUpdate,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> CodingChallengeRead:
    """Update a coding challenge."""
    challenge = (
        await coding_crud.get_challenge_by_id(session, challenge_id)
        if current_user.role == UserRole.admin
        else await coding_crud.get_challenge_by_id_and_owner(session, challenge_id=challenge_id, owner_id=current_user.id)
    )
    if not challenge:
        raise NotFoundException("Coding challenge not found.")

    next_active_from = payload.active_from or challenge.active_from
    next_active_until = payload.active_until or challenge.active_until
    if ensure_utc(next_active_from) >= ensure_utc(next_active_until):
        raise BadRequestException("active_until must be after active_from.")

    if payload.group_id is not None:
        group = (
            await group_crud.get_by_id(session, payload.group_id)
            if current_user.role == UserRole.admin
            else await group_crud.get_by_id_and_owner(session, group_id=payload.group_id, owner_id=current_user.id)
        )
        if not group:
            raise BadRequestException("Selected group was not found for this teacher.")

    updated = await coding_crud.update_challenge(session, challenge=challenge, payload=payload)
    return CodingChallengeRead.from_model(updated)


@router.delete("/coding-challenges/{challenge_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_challenge(
    challenge_id: int,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> None:
    """Delete a coding challenge."""
    challenge = (
        await coding_crud.get_challenge_by_id(session, challenge_id)
        if current_user.role == UserRole.admin
        else await coding_crud.get_challenge_by_id_and_owner(session, challenge_id=challenge_id, owner_id=current_user.id)
    )
    if not challenge:
        raise NotFoundException("Coding challenge not found.")

    await coding_crud.delete_challenge(session, challenge=challenge)


@router.get("/coding/{link_uuid}", response_model=PublicCodingChallengeRead)
@limiter.limit(settings.rate_limit_public_test)
async def get_public_challenge(
    request: Request,
    link_uuid: str,
    session: AsyncSessionDep,
) -> PublicCodingChallengeRead:
    """Return an active coding challenge."""
    challenge = await coding_crud.get_challenge_by_link_uuid(session, link_uuid)
    if not challenge:
        raise NotFoundException("Coding challenge link is invalid or inactive.")

    _validate_active_window(challenge)

    return PublicCodingChallengeRead.from_model(
        challenge,
        available_groups=_build_available_groups(challenge),
        max_allowed_violations=settings.max_allowed_violations,
    )


@router.post("/coding/run/{challenge_id}", response_model=CodingExecutionRead)
@limiter.limit(settings.rate_limit_submission)
async def run_coding_challenge(
    request: Request,
    challenge_id: int,
    payload: CodingSubmissionCreate,
    session: AsyncSessionDep,
) -> CodingExecutionRead:
    """Evaluate Python code against visible cases without persisting a submission."""
    challenge = await coding_crud.get_challenge_by_id(session, challenge_id)
    if not challenge:
        raise NotFoundException("Coding challenge is unavailable.")

    _validate_active_window(challenge)
    _resolve_student_group_id(challenge, payload.student_group_id)
    if payload.violations > settings.max_allowed_violations:
        raise BadRequestException("Session blocked after repeated monitoring violations.")

    visible_cases = [case for case in challenge.test_cases_json if not case.get("is_hidden", False)]
    if not visible_cases:
        raise BadRequestException("This challenge has no visible test cases configured for Run.")

    case_results = evaluate_python_submission(
        function_name=challenge.function_name,
        code=payload.code,
        test_cases=visible_cases,
    )
    return _build_execution_response(case_results)


@router.post("/coding/submit/{challenge_id}", response_model=CodingSubmissionRead, status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.rate_limit_submission)
async def submit_coding_challenge(
    request: Request,
    challenge_id: int,
    payload: CodingSubmissionCreate,
    session: AsyncSessionDep,
) -> CodingSubmissionRead:
    """Evaluate and persist a Python coding submission."""
    challenge = await coding_crud.get_challenge_by_id(session, challenge_id)
    if not challenge:
        raise NotFoundException("Coding challenge is unavailable.")

    _validate_active_window(challenge)
    student_group_id = _resolve_student_group_id(challenge, payload.student_group_id)
    if payload.violations > settings.max_allowed_violations:
        case_results = []
        execution = _build_cheat_execution(total_count=len(challenge.test_cases_json))
    else:
        case_results = evaluate_python_submission(
            function_name=challenge.function_name,
            code=payload.code,
            test_cases=challenge.test_cases_json,
        )
        execution = _build_execution_response(case_results)

    submission = await coding_crud.create_submission(
        session,
        challenge_id=challenge.id,
        student_name=payload.student_name,
        student_group_id=student_group_id,
        code=payload.code,
        passed_count=execution.passed_count,
        total_count=execution.total_count,
        violations=payload.violations,
        status=execution.status,
        results_json=[item.model_dump() for item in case_results],
    )
    return CodingSubmissionRead.from_model(submission)


@router.get("/coding-challenges/{challenge_id}/submissions", response_model=list[CodingSubmissionRead])
async def list_coding_submissions(
    challenge_id: int,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> list[CodingSubmissionRead]:
    """List all coding submissions for one challenge."""
    challenge = await _get_owned_challenge(session, current_user, challenge_id)
    submissions = sorted(
        getattr(challenge, "submissions", []) or [],
        key=lambda item: ensure_utc(item.submitted_at),
        reverse=True,
    )
    return [CodingSubmissionRead.from_model(submission) for submission in submissions]


@router.get("/coding-challenges/{challenge_id}/students", response_model=list[CodingStudentSummaryRead])
async def list_coding_students(
    challenge_id: int,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> list[CodingStudentSummaryRead]:
    """List students who submitted a specific coding challenge."""
    challenge = await _get_owned_challenge(session, current_user, challenge_id)
    return build_coding_student_summaries(challenge=challenge)


@router.get("/coding-challenges/{challenge_id}/students/{student_name}/dashboard", response_model=CodingStudentDashboardRead)
async def coding_student_dashboard(
    challenge_id: int,
    student_name: str,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> CodingStudentDashboardRead:
    """Return a dashboard for one student's coding attempts on one challenge."""
    challenge = await _get_owned_challenge(session, current_user, challenge_id)
    return build_coding_student_dashboard(challenge=challenge, student_name=student_name)
