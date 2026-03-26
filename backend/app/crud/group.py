"""Group persistence helpers."""

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.group import Group
from app.schemas.group import GroupCreate, GroupUpdate


async def create(session: AsyncSession, *, payload: GroupCreate, creator_id: int) -> Group:
    """Create a new group for a teacher."""
    group = Group(
        name=payload.name,
        class_weekday=payload.class_weekday,
        starts_on=payload.starts_on,
        ends_on=payload.ends_on,
        timezone=payload.timezone,
        creator_id=creator_id,
    )
    session.add(group)
    await session.commit()
    stored = await get_by_id(session, group.id)
    assert stored is not None
    return stored


async def list_by_owner(session: AsyncSession, *, owner_id: int) -> list[Group]:
    """List groups owned by a teacher."""
    statement: Select[tuple[Group]] = (
        select(Group)
        .where(Group.creator_id == owner_id)
        .options(selectinload(Group.tests))
        .order_by(Group.name.asc())
    )
    rows = await session.scalars(statement)
    return list(rows.all())


async def list_all(session: AsyncSession) -> list[Group]:
    """List all groups for admin reporting."""
    statement: Select[tuple[Group]] = (
        select(Group)
        .options(selectinload(Group.tests), selectinload(Group.creator))
        .order_by(Group.name.asc())
    )
    rows = await session.scalars(statement)
    return list(rows.all())


async def get_by_id(session: AsyncSession, group_id: int) -> Group | None:
    """Fetch group by primary key."""
    statement = (
        select(Group)
        .where(Group.id == group_id)
        .options(selectinload(Group.tests), selectinload(Group.creator))
    )
    return await session.scalar(statement)


async def get_by_id_and_owner(session: AsyncSession, *, group_id: int, owner_id: int) -> Group | None:
    """Fetch teacher-owned group by id."""
    statement = (
        select(Group)
        .where(Group.id == group_id, Group.creator_id == owner_id)
        .options(selectinload(Group.tests), selectinload(Group.creator))
    )
    return await session.scalar(statement)


async def update(session: AsyncSession, *, group: Group, payload: GroupUpdate) -> Group:
    """Update an existing group."""
    values = payload.model_dump(exclude_unset=True)
    for field, value in values.items():
        setattr(group, field, value)

    session.add(group)
    await session.commit()
    stored = await get_by_id(session, group.id)
    assert stored is not None
    return stored


async def delete(session: AsyncSession, *, group: Group) -> None:
    """Delete a group."""
    await session.delete(group)
    await session.commit()
