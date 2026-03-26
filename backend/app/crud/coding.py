"""Coding challenge persistence helpers."""

from uuid import uuid4

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.coding import CodingChallenge, CodingSubmission
from app.models.user import User
from app.schemas.coding import CodingChallengeCreate, CodingChallengeUpdate


async def create_challenge(
    session: AsyncSession,
    *,
    payload: CodingChallengeCreate,
    creator_id: int,
) -> CodingChallenge:
    """Create a coding challenge."""
    challenge = CodingChallenge(
        title=payload.title,
        description=payload.description,
        function_name=payload.function_name,
        starter_code=payload.starter_code,
        duration_minutes=payload.duration_minutes,
        active_from=payload.active_from,
        active_until=payload.active_until,
        group_id=payload.group_id,
        link_uuid=str(uuid4()),
        creator_id=creator_id,
        test_cases_json=[case.model_dump() for case in payload.test_cases_json],
    )
    session.add(challenge)
    await session.commit()
    stored = await get_challenge_by_id(session, challenge.id)
    assert stored is not None
    return stored


async def list_challenges_by_owner(session: AsyncSession, *, owner_id: int) -> list[CodingChallenge]:
    """List challenges authored by a teacher."""
    statement: Select[tuple[CodingChallenge]] = (
        select(CodingChallenge)
        .where(CodingChallenge.creator_id == owner_id)
        .options(selectinload(CodingChallenge.group), selectinload(CodingChallenge.submissions))
        .order_by(CodingChallenge.active_from.desc())
    )
    rows = await session.scalars(statement)
    return list(rows.all())


async def list_all_challenges(session: AsyncSession) -> list[CodingChallenge]:
    """List all challenges for admin reporting."""
    statement: Select[tuple[CodingChallenge]] = (
        select(CodingChallenge)
        .options(
            selectinload(CodingChallenge.group),
            selectinload(CodingChallenge.submissions),
            selectinload(CodingChallenge.creator),
        )
        .order_by(CodingChallenge.active_from.desc())
    )
    rows = await session.scalars(statement)
    return list(rows.all())


async def get_challenge_by_id(session: AsyncSession, challenge_id: int) -> CodingChallenge | None:
    """Fetch a challenge by id."""
    statement = (
        select(CodingChallenge)
        .where(CodingChallenge.id == challenge_id)
        .options(
            selectinload(CodingChallenge.group),
            selectinload(CodingChallenge.creator).selectinload(User.groups),
            selectinload(CodingChallenge.submissions).selectinload(CodingSubmission.student_group),
        )
    )
    return await session.scalar(statement)


async def get_challenge_by_id_and_owner(
    session: AsyncSession,
    *,
    challenge_id: int,
    owner_id: int,
) -> CodingChallenge | None:
    """Fetch an owned challenge by id."""
    statement = (
        select(CodingChallenge)
        .where(CodingChallenge.id == challenge_id, CodingChallenge.creator_id == owner_id)
        .options(
            selectinload(CodingChallenge.group),
            selectinload(CodingChallenge.creator).selectinload(User.groups),
            selectinload(CodingChallenge.submissions).selectinload(CodingSubmission.student_group),
        )
    )
    return await session.scalar(statement)


async def get_challenge_by_link_uuid(session: AsyncSession, link_uuid: str) -> CodingChallenge | None:
    """Fetch a challenge by public link."""
    statement = (
        select(CodingChallenge)
        .where(CodingChallenge.link_uuid == link_uuid)
        .options(
            selectinload(CodingChallenge.group),
            selectinload(CodingChallenge.creator).selectinload(User.groups),
        )
    )
    return await session.scalar(statement)


async def update_challenge(
    session: AsyncSession,
    *,
    challenge: CodingChallenge,
    payload: CodingChallengeUpdate,
) -> CodingChallenge:
    """Update a coding challenge."""
    values = payload.model_dump(exclude_unset=True)
    if "test_cases_json" in values:
        values["test_cases_json"] = [
            case.model_dump() if hasattr(case, "model_dump") else case
            for case in values["test_cases_json"]
        ]
    for field, value in values.items():
        setattr(challenge, field, value)
    session.add(challenge)
    await session.commit()
    stored = await get_challenge_by_id(session, challenge.id)
    assert stored is not None
    return stored


async def delete_challenge(session: AsyncSession, *, challenge: CodingChallenge) -> None:
    """Delete a coding challenge."""
    await session.delete(challenge)
    await session.commit()


async def create_submission(
    session: AsyncSession,
    *,
    challenge_id: int,
    student_name: str,
    student_group_id: int | None,
    code: str,
    passed_count: int,
    total_count: int,
    violations: int,
    status: str,
    results_json: list[dict],
) -> CodingSubmission:
    """Persist a coding submission."""
    submission = CodingSubmission(
        challenge_id=challenge_id,
        student_group_id=student_group_id,
        student_name=student_name,
        code=code,
        passed_count=passed_count,
        total_count=total_count,
        violations=violations,
        status=status,
        results_json=results_json,
    )
    session.add(submission)
    await session.commit()
    stored = await get_submission_by_id(session, submission.id)
    assert stored is not None
    return stored


async def get_submission_by_id(session: AsyncSession, submission_id: int) -> CodingSubmission | None:
    """Fetch a coding submission by id."""
    statement = (
        select(CodingSubmission)
        .where(CodingSubmission.id == submission_id)
        .options(
            selectinload(CodingSubmission.student_group),
            selectinload(CodingSubmission.challenge).selectinload(CodingChallenge.group),
        )
    )
    return await session.scalar(statement)


async def list_submissions_for_owner(session: AsyncSession, *, owner_id: int) -> list[CodingSubmission]:
    """List coding submissions for a teacher's challenges."""
    statement: Select[tuple[CodingSubmission]] = (
        select(CodingSubmission)
        .join(CodingSubmission.challenge)
        .where(CodingChallenge.creator_id == owner_id)
        .options(
            selectinload(CodingSubmission.challenge).selectinload(CodingChallenge.group),
            selectinload(CodingSubmission.student_group),
        )
        .order_by(CodingSubmission.submitted_at.desc())
    )
    rows = await session.scalars(statement)
    return list(rows.all())
