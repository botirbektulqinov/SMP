"""Authentication endpoints."""

import logging

from fastapi import APIRouter, Request, status

from app.core.config import get_settings
from app.core.exceptions import ConflictException, UnauthorizedException
from app.core.rate_limit import limiter
from app.core.security import create_access_token, get_password_hash, verify_password
from app.crud import user as user_crud
from app.db.session import AsyncSessionDep
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserRead

router = APIRouter()
logger = logging.getLogger(__name__)
settings = get_settings()


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.rate_limit_register)
async def register_teacher(
    request: Request,
    payload: RegisterRequest,
    session: AsyncSessionDep,
) -> UserRead:
    """Register an authenticated user account."""
    existing_user = await user_crud.get_by_email(session, payload.email)
    if existing_user:
        raise ConflictException("A user with this email already exists.")

    user = await user_crud.create(
        session,
        name=payload.name,
        email=payload.email,
        password_hash=get_password_hash(payload.password),
        role=payload.role,
    )
    logger.info("User registered", extra={"email": user.email, "role": user.role.value})
    return UserRead.model_validate(user)


@router.post("/login", response_model=TokenResponse)
@limiter.limit(settings.rate_limit_login)
async def login(
    request: Request,
    payload: LoginRequest,
    session: AsyncSessionDep,
) -> TokenResponse:
    """Authenticate a teacher and issue a JWT token."""
    user = await user_crud.get_by_email(session, payload.email)
    if not user or not verify_password(payload.password, user.password_hash):
        raise UnauthorizedException("Invalid email or password.")

    token = create_access_token(subject=str(user.id))
    logger.info("Teacher logged in", extra={"email": user.email})
    return TokenResponse(access_token=token, user=UserRead.model_validate(user))
