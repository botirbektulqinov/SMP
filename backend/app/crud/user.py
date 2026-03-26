"""User persistence helpers."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.test import Test
from app.models.user import User, UserRole


async def get_by_email(session: AsyncSession, email: str) -> User | None:
    """Fetch a user by email."""
    return await session.scalar(select(User).where(User.email == email))


async def create(
    session: AsyncSession,
    *,
    name: str,
    email: str,
    password_hash: str,
    role: UserRole,
) -> User:
    """Create a new user."""
    user = User(
        name=name,
        email=email,
        password_hash=password_hash,
        role=role,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def get_by_id(session: AsyncSession, user_id: int) -> User | None:
    """Fetch a user by primary key."""
    return await session.get(User, user_id)


async def list_all(session: AsyncSession) -> list[User]:
    """Return all users with their tests loaded."""
    rows = await session.scalars(
        select(User).options(selectinload(User.tests).selectinload(Test.results)).order_by(User.name.asc())
    )
    return list(rows.all())


async def count_by_role(session: AsyncSession, role: UserRole) -> int:
    """Count users by role."""
    return int(await session.scalar(select(func.count(User.id)).where(User.role == role)) or 0)


async def count_all(session: AsyncSession) -> int:
    """Count all authenticated users."""
    return int(await session.scalar(select(func.count(User.id))) or 0)
