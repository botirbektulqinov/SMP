"""Application-specific exceptions and handlers."""

import logging

from fastapi import Request, status
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class DomainException(Exception):
    """Base exception for controlled API errors."""

    def __init__(self, detail: str, status_code: int) -> None:
        self.detail = detail
        self.status_code = status_code
        super().__init__(detail)


class ConflictException(DomainException):
    """Conflict error."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail=detail, status_code=status.HTTP_409_CONFLICT)


class NotFoundException(DomainException):
    """Resource not found error."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail=detail, status_code=status.HTTP_404_NOT_FOUND)


class UnauthorizedException(DomainException):
    """Unauthorized access error."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail=detail, status_code=status.HTTP_401_UNAUTHORIZED)


class BadRequestException(DomainException):
    """Bad request error."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail=detail, status_code=status.HTTP_400_BAD_REQUEST)


async def domain_exception_handler(_: Request, exc: DomainException) -> JSONResponse:
    """Serialize known domain errors in a consistent shape."""
    logger.warning("Domain exception", extra={"detail": exc.detail, "status_code": exc.status_code})
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
