from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import get_db
from app.deps import get_app_settings, get_current_user
from app.flagsmith.client import FlagsmithError
from app.models import User
from app.schemas import WorkspaceOut
from app.serializers import investigation_summary, workspace_flags
from app.services.flagsmith_service import (
    FlagsmithNotConfigured,
    FlagsmithService,
    FlagsmithTargetError,
)
from app.services.investigations import list_investigations

router = APIRouter(tags=["workspace"])


@router.get("/workspace", response_model=WorkspaceOut)
def workspace(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    user: User = Depends(get_current_user),
) -> dict:
    recent = [
        investigation_summary(investigation)
        for investigation in list_investigations(db, limit=5)
    ]

    base = {
        "project": settings.flagsleuth_project_name,
        "environment": settings.flagsleuth_environment_name,
        "flagsmith_configured": settings.flagsmith_configured,
        "demo_mode": settings.demo_mode,
        "llm_configured": settings.llm_configured,
        "recent_investigations": recent,
    }

    service = FlagsmithService(settings)
    try:
        capture = service.workspace()
    except (FlagsmithNotConfigured, FlagsmithTargetError, FlagsmithError) as exc:
        return {
            **base,
            "connected": False,
            "data_source": "unavailable",
            "flags": [],
            "document_hash": None,
            "fetched_at": None,
            "message": str(exc),
        }

    if capture is None:
        return {
            **base,
            "connected": False,
            "data_source": "unavailable",
            "flags": [],
            "document_hash": None,
            "fetched_at": None,
            "message": (
                "Flagsmith is not configured. Add FLAGSMITH_API_TOKEN and "
                "FLAGSMITH_SERVER_KEY to .env, then restart the API."
            ),
        }

    snapshot = capture.snapshot
    message = None
    if capture.data_source == "synthetic":
        message = (
            "Synthetic demo data. No live Flagsmith connection is used and no "
            "write can be applied. Set FLAGSLEUTH_DEMO_MODE=false for live data."
        )

    return {
        **base,
        "connected": capture.data_source == "live",
        "data_source": capture.data_source,
        "flags": workspace_flags(snapshot),
        "document_hash": snapshot.document_hash,
        "fetched_at": snapshot.fetched_at,
        "message": message,
    }
