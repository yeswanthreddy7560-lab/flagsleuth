from __future__ import annotations

from fastapi import HTTPException, status

from app.flagsmith.client import (
    FlagsmithAuthError,
    FlagsmithError,
    FlagsmithNotFoundError,
    FlagsmithRateLimitError,
    FlagsmithUnavailableError,
)
from app.services.flagsmith_service import (
    FlagsmithNotConfigured,
    FlagsmithTargetError,
    FlagsmithWriteRefused,
)


def raise_flagsmith_http(exc: Exception) -> None:
    """Translate a Flagsmith integration failure into a safe HTTP error."""
    if isinstance(exc, FlagsmithNotConfigured):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    if isinstance(exc, FlagsmithTargetError):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    if isinstance(exc, FlagsmithWriteRefused):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    if isinstance(exc, FlagsmithRateLimitError):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
        ) from exc
    if isinstance(exc, FlagsmithAuthError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    if isinstance(exc, FlagsmithNotFoundError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    if isinstance(exc, FlagsmithUnavailableError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    if isinstance(exc, FlagsmithError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    raise exc
