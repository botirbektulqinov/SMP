"""Application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import DomainException, domain_exception_handler
from app.core.logging import configure_logging
from app.core.rate_limit import limiter
from app.services.ocr import get_ocr_runtime_status, log_ocr_runtime_status

settings = get_settings()
configure_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Handle application startup and shutdown hooks."""
    log_ocr_runtime_status()
    yield


app = FastAPI(
    title=settings.project_name,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_exception_handler(DomainException, domain_exception_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.backend_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health", tags=["health"])
async def healthcheck() -> dict[str, str]:
    """Simple health endpoint for local checks and container probes."""
    return {"status": "ok"}


@app.get("/health/ocr", tags=["health"])
async def ocr_healthcheck() -> dict[str, str | bool]:
    """OCR runtime health endpoint for deployment diagnostics."""
    is_available, message = get_ocr_runtime_status()
    return {"available": is_available, "details": message}
