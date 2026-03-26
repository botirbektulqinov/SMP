"""Teacher/admin group management endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import require_teacher
from app.core.exceptions import BadRequestException, NotFoundException
from app.crud import group as group_crud
from app.db.session import AsyncSessionDep
from app.models.user import User, UserRole
from app.schemas.group import GroupCreate, GroupRead, GroupUpdate

router = APIRouter()


@router.get("", response_model=list[GroupRead])
async def list_groups(
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> list[GroupRead]:
    """List groups available to the current authenticated user."""
    rows = (
        await group_crud.list_all(session)
        if current_user.role == UserRole.admin
        else await group_crud.list_by_owner(session, owner_id=current_user.id)
    )
    return [GroupRead.from_model(group) for group in rows]


@router.post("", response_model=GroupRead, status_code=status.HTTP_201_CREATED)
async def create_group(
    payload: GroupCreate,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> GroupRead:
    """Create a teacher group with weekly schedule settings."""
    if payload.class_weekday < 0 or payload.class_weekday > 6:
        raise BadRequestException("class_weekday must be in the range 0..6.")

    group = await group_crud.create(session, payload=payload, creator_id=current_user.id)
    return GroupRead.from_model(group)


@router.put("/{group_id}", response_model=GroupRead)
async def update_group(
    group_id: int,
    payload: GroupUpdate,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> GroupRead:
    """Update an existing group."""
    group = (
        await group_crud.get_by_id(session, group_id)
        if current_user.role == UserRole.admin
        else await group_crud.get_by_id_and_owner(session, group_id=group_id, owner_id=current_user.id)
    )
    if not group:
        raise NotFoundException("Group not found.")

    starts_on = payload.starts_on or group.starts_on
    ends_on = payload.ends_on or group.ends_on
    if starts_on > ends_on:
        raise BadRequestException("ends_on must be greater than or equal to starts_on.")

    updated = await group_crud.update(session, group=group, payload=payload)
    return GroupRead.from_model(updated)


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(
    group_id: int,
    session: AsyncSessionDep,
    current_user: Annotated[User, Depends(require_teacher)],
) -> None:
    """Delete a group."""
    group = (
        await group_crud.get_by_id(session, group_id)
        if current_user.role == UserRole.admin
        else await group_crud.get_by_id_and_owner(session, group_id=group_id, owner_id=current_user.id)
    )
    if not group:
        raise NotFoundException("Group not found.")

    await group_crud.delete(session, group=group)
