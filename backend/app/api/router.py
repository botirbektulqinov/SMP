"""Root API router."""

from fastapi import APIRouter

from app.api.routers import admin, auth, coding, groups, public, results, tests

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(groups.router, prefix="/groups", tags=["groups"])
api_router.include_router(tests.router, prefix="/tests", tags=["tests"])
api_router.include_router(coding.router, tags=["coding"])
api_router.include_router(results.router, prefix="/results", tags=["results"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
api_router.include_router(public.router, tags=["public"])
