"""Admin-only endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import require_admin
from app.crud import result as result_crud
from app.crud import test as test_crud
from app.crud import user as user_crud
from app.db.session import AsyncSessionDep
from app.models.user import User
from app.schemas.dashboard import AdminOverviewRead
from app.services.analytics import build_admin_overview

router = APIRouter()


@router.get("/overview", response_model=AdminOverviewRead)
async def admin_overview(
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_admin)],
) -> AdminOverviewRead:
    """Return system-wide information for admins."""
    users = await user_crud.list_all(session)
    tests = await test_crud.list_all(session)
    results = await result_crud.list_all(session)
    return build_admin_overview(users=users, tests=tests, results=results)
