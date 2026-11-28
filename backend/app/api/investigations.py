from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.errors import raise_flagsmith_http
from app.config import Settings
from app.db import get_db
from app.deps import get_app_settings, get_current_user, require_admin
from app.flagsmith.client import FlagsmithError
from app.models import Investigation, User
from app.schemas import (
    ApprovalApply,
    ApprovalApplyOut,
    ApprovalDecision,
    ExperimentOut,
    InvestigationCreate,
    InvestigationDetailOut,
    InvestigationSummaryOut,
)
from app.serializers import (
    experiment_out,
    investigation_detail,
    investigation_summary,
)
from app.services.flagsmith_service import (
    FlagsmithNotConfigured,
    FlagsmithTargetError,
    FlagsmithWriteRefused,
)
from app.services.investigations import (
    ApprovalConflict,
    ApprovalError,
    apply_approval,
    create_investigation,
    decide_approval,
    get_investigation,
    list_investigations,
)

router = APIRouter(prefix="/investigations", tags=["investigations"])


def _get_or_404(db: Session, investigation_id: str) -> Investigation:
    investigation = get_investigation(db, investigation_id)
    if investigation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigation not found.",
        )
    return investigation


@router.get("", response_model=list[InvestigationSummaryOut])
def index(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    return [
        investigation_summary(investigation)
        for investigation in list_investigations(db)
    ]


@router.post(
    "",
    response_model=InvestigationDetailOut,
    status_code=status.HTTP_201_CREATED,
)
def create(
    payload: InvestigationCreate,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    user: User = Depends(get_current_user),
) -> dict:
    try:
        investigation = create_investigation(
            db, user=user, payload=payload, settings=settings
        )
    except (FlagsmithNotConfigured, FlagsmithTargetError, FlagsmithError) as exc:
        raise_flagsmith_http(exc)
    return investigation_detail(investigation)


@router.get("/{investigation_id}", response_model=InvestigationDetailOut)
def show(
    investigation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    return investigation_detail(_get_or_404(db, investigation_id))


@router.get(
    "/{investigation_id}/experiments",
    response_model=list[ExperimentOut],
)
def experiments(
    investigation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict]:
    investigation = _get_or_404(db, investigation_id)
    return [experiment_out(experiment) for experiment in investigation.experiments]


@router.post(
    "/{investigation_id}/approval/decision",
    response_model=InvestigationDetailOut,
)
def decide(
    investigation_id: str,
    payload: ApprovalDecision,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
) -> dict:
    investigation = _get_or_404(db, investigation_id)
    try:
        investigation = decide_approval(
            db,
            user=user,
            investigation=investigation,
            decision=payload.decision,
            note=payload.note,
            confirm=payload.confirm,
        )
    except ApprovalConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    except ApprovalError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    return investigation_detail(investigation)


@router.post(
    "/{investigation_id}/approval/apply",
    response_model=ApprovalApplyOut,
)
def apply(
    investigation_id: str,
    payload: ApprovalApply,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    user: User = Depends(require_admin),
) -> dict:
    investigation = _get_or_404(db, investigation_id)
    try:
        investigation = apply_approval(
            db,
            user=user,
            investigation=investigation,
            confirm=payload.confirm,
            expected_snapshot_hash=payload.expected_snapshot_hash,
            settings=settings,
        )
    except FlagsmithWriteRefused as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    except ApprovalConflict as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    except ApprovalError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    except FlagsmithError as exc:
        raise_flagsmith_http(exc)

    approval = investigation.approval
    assert approval is not None
    result = approval.apply_result or {}
    verified = bool(result.get("verified_fix"))
    message = (
        "The change was applied and the deterministic scenario now passes."
        if verified
        else "The change did not verify. The previous state was restored."
        if approval.status == "rolled_back"
        else "The change did not verify and the rollback did not complete. "
        "Check Flagsmith immediately."
    )
    return {
        "status": approval.status,
        "message": message,
        "apply_result": result,
    }
