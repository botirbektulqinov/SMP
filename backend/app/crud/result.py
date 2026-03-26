"""Result persistence helpers."""

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.result import Result
from app.models.test import Test


async def create(
    session: AsyncSession,
    *,
    test_id: int,
    student_name: str,
    student_group_id: int | None,
    score: int,
    violations: int,
    answers_json: list[int | None],
    status: str,
) -> Result:
    """Persist a submission result."""
    result = Result(
        test_id=test_id,
        student_group_id=student_group_id,
        student_name=student_name,
        score=score,
        violations=violations,
        answers_json=answers_json,
        status=status,
    )
    session.add(result)
    await session.commit()
    await session.refresh(result)
    return result


async def list_for_owner(session: AsyncSession, *, owner_id: int) -> list[Result]:
    """Return results for tests owned by the specified teacher."""
    statement: Select[tuple[Result]] = (
        select(Result)
        .join(Result.test)
        .where(Test.creator_id == owner_id)
        .options(selectinload(Result.test).selectinload(Test.group), selectinload(Result.student_group))
        .order_by(Result.submitted_at.desc())
    )
    rows = await session.scalars(statement)
    return list(rows.all())


async def list_all(session: AsyncSession) -> list[Result]:
    """Return all results for admin reporting."""
    statement: Select[tuple[Result]] = (
        select(Result)
        .options(
            selectinload(Result.test).selectinload(Test.creator),
            selectinload(Result.test).selectinload(Test.group),
            selectinload(Result.student_group),
        )
        .order_by(Result.submitted_at.desc())
    )
    rows = await session.scalars(statement)
    return list(rows.all())
