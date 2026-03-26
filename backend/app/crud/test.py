"""Test persistence helpers."""

from uuid import uuid4

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.test import Test
from app.models.user import User
from app.schemas.test import TestCreate, TestUpdate


async def create(session: AsyncSession, *, payload: TestCreate, creator_id: int) -> Test:
    """Create a test record."""
    exam = Test(
        title=payload.title,
        questions_json=[question.model_dump() for question in payload.questions_json],
        duration_minutes=payload.duration_minutes,
        active_from=payload.active_from,
        active_until=payload.active_until,
        group_id=payload.group_id,
        link_uuid=str(uuid4()),
        creator_id=creator_id,
    )
    session.add(exam)
    await session.commit()
    stored = await get_by_id(session, exam.id)
    assert stored is not None
    return stored


async def list_by_owner(session: AsyncSession, *, owner_id: int) -> list[Test]:
    """List all tests created by a teacher."""
    statement: Select[tuple[Test]] = (
        select(Test)
        .where(Test.creator_id == owner_id)
        .options(selectinload(Test.creator), selectinload(Test.group), selectinload(Test.results))
        .order_by(Test.active_from.desc())
    )
    rows = await session.scalars(statement)
    return list(rows.all())


async def list_all(session: AsyncSession) -> list[Test]:
    """List all tests for admin reporting."""
    statement: Select[tuple[Test]] = (
        select(Test)
        .options(selectinload(Test.creator), selectinload(Test.group), selectinload(Test.results))
        .order_by(Test.active_from.desc())
    )
    rows = await session.scalars(statement)
    return list(rows.all())


async def get_by_id(session: AsyncSession, test_id: int) -> Test | None:
    """Fetch a test by id."""
    statement = (
        select(Test)
        .where(Test.id == test_id)
        .options(
            selectinload(Test.results),
            selectinload(Test.creator).selectinload(User.groups),
            selectinload(Test.group),
        )
    )
    return await session.scalar(statement)


async def get_by_link_uuid(session: AsyncSession, link_uuid: str) -> Test | None:
    """Fetch a test by its public UUID."""
    statement = (
        select(Test)
        .where(Test.link_uuid == link_uuid)
        .options(selectinload(Test.group), selectinload(Test.creator).selectinload(User.groups))
    )
    return await session.scalar(statement)


async def get_by_id_and_owner(session: AsyncSession, *, test_id: int, owner_id: int) -> Test | None:
    """Fetch a teacher-owned test."""
    statement = (
        select(Test)
        .where(Test.id == test_id, Test.creator_id == owner_id)
        .options(
            selectinload(Test.results),
            selectinload(Test.creator).selectinload(User.groups),
            selectinload(Test.group),
        )
    )
    return await session.scalar(statement)


async def update(session: AsyncSession, *, exam: Test, payload: TestUpdate) -> Test:
    """Apply a partial update to a test record."""
    values = payload.model_dump(exclude_unset=True)
    if "questions_json" in values:
        values["questions_json"] = [question.model_dump() for question in values["questions_json"]]

    for field, value in values.items():
        setattr(exam, field, value)

    session.add(exam)
    await session.commit()
    stored = await get_by_id(session, exam.id)
    assert stored is not None
    return stored


async def delete(session: AsyncSession, *, exam: Test) -> None:
    """Delete a test and cascade its related results."""
    await session.delete(exam)
    await session.commit()
