from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, health, investigations, workspace
from app.config import get_settings
from app.db import init_db

settings = get_settings()

INSECURE_JWT_SECRETS = {"dev-only-change-me", "flagsleuth-test-secret"}


def _validate_production_settings() -> None:
    if settings.environment != "production":
        return
    if settings.demo_mode:
        raise RuntimeError(
            "FLAGSLEUTH_DEMO_MODE must be false in production. Synthetic data "
            "must never be presented as a live environment."
        )
    if settings.jwt_secret in INSECURE_JWT_SECRETS or len(settings.jwt_secret) < 32:
        raise RuntimeError(
            "JWT_SECRET must be a unique value of at least 32 characters in "
            "production."
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    _validate_production_settings()
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description=(
        "FlagSleuth finds the smallest feature-flag combination responsible for "
        "a failure and requires human approval before any Flagsmith write."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Cache-Control", "no-store")
    return response


app.include_router(health.router, prefix=settings.api_prefix)
app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(workspace.router, prefix=settings.api_prefix)
app.include_router(investigations.router, prefix=settings.api_prefix)


@app.get("/", tags=["meta"])
def root() -> dict:
    return {
        "app": settings.app_name,
        "version": "0.1.0",
        "docs": "/docs",
        "health": f"{settings.api_prefix}/health",
    }
