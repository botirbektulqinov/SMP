"""Protected result endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import require_teacher
from app.core.exceptions import NotFoundException
from app.crud import group as group_crud
from app.crud import result as result_crud
from app.crud import test as test_crud
from app.db.session import AsyncSessionDep
from app.models.user import User, UserRole
from app.schemas.dashboard import GroupStudentRead, StudentDashboardRead, TeacherAnalyticsRead
from app.schemas.result import ResultRead
from app.services.analytics import build_group_students, build_student_dashboard, build_teacher_analytics

router = APIRouter()


@router.get("", response_model=list[ResultRead])
async def list_results(
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> list[ResultRead]:
    """Return all results for tests owned by the current teacher."""
    rows = (
        await result_crud.list_all(session)
        if current_user.role == UserRole.admin
        else await result_crud.list_for_owner(session, owner_id=current_user.id)
    )
    return [ResultRead.from_model(row) for row in rows]


@router.get("/analytics", response_model=TeacherAnalyticsRead)
async def teacher_analytics(
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> TeacherAnalyticsRead:
    """Return teacher analytics across tests, students, and topics."""
    if current_user.role == UserRole.admin:
        tests = await test_crud.list_all(session)
        results = await result_crud.list_all(session)
    else:
        tests = await test_crud.list_by_owner(session, owner_id=current_user.id)
        results = await result_crud.list_for_owner(session, owner_id=current_user.id)
    return build_teacher_analytics(tests=tests, results=results)


@router.get("/groups/{group_id}/students", response_model=list[GroupStudentRead])
async def list_group_students(
    group_id: int,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> list[GroupStudentRead]:
    """Return student summaries inside one group."""
    group = (
        await group_crud.get_by_id(session, group_id)
        if current_user.role == UserRole.admin
        else await group_crud.get_by_id_and_owner(session, group_id=group_id, owner_id=current_user.id)
    )
    if not group:
        raise NotFoundException("Group not found.")

    results = (
        await result_crud.list_all(session)
        if current_user.role == UserRole.admin
        else await result_crud.list_for_owner(session, owner_id=current_user.id)
    )
    return build_group_students(group=group, results=results)


@router.get("/student-dashboard", response_model=StudentDashboardRead)
async def student_dashboard(
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
    student_name: str = Query(min_length=2),
    group_id: int = Query(..., ge=1),
) -> StudentDashboardRead:
    """Return a topic dashboard for one student inside one group."""
    group = (
        await group_crud.get_by_id(session, group_id)
        if current_user.role == UserRole.admin
        else await group_crud.get_by_id_and_owner(session, group_id=group_id, owner_id=current_user.id)
    )
    if not group:
        raise NotFoundException("Group not found.")

    results = (
        await result_crud.list_all(session)
        if current_user.role == UserRole.admin
        else await result_crud.list_for_owner(session, owner_id=current_user.id)
    )
    return build_student_dashboard(student_name=student_name, group=group, results=results)
