from __future__ import annotations

import logging
import time
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.agent import (
    build_plan,
    build_report,
    choose_remediation,
    finalize_plan,
    mark_plan_failed,
)
from app.config import Settings
from app.demo.scenario import DEMO_SCENARIO
from app.engine import (
    Cart,
    CartItem,
    ExperimentRunner,
    FlakyScenarioError,
    Identity,
    LocalFlagEvaluator,
    Minimiser,
    Scenario,
    ScenarioNotReproducible,
)
from app.engine.models import ExperimentOutcome
from app.models import (
    Approval,
    Experiment,
    Investigation,
    User,
    utcnow,
)
from app.models import (
    Snapshot as SnapshotModel,
)
from app.schemas import InvestigationCreate
from app.services import audit
from app.services.flagsmith_service import (
    FlagsmithService,
    FlagsmithWriteRefused,
)

logger = logging.getLogger(__name__)


class InvestigationNotFound(RuntimeError):
    pass


class ApprovalError(RuntimeError):
    """The requested approval action is not valid."""


class ApprovalConflict(ApprovalError):
    """The environment or approval state has moved since the snapshot."""


def scenario_from_payload(payload: InvestigationCreate) -> Scenario:
    if payload.scenario is None:
        return DEMO_SCENARIO

    data = payload.scenario
    return Scenario(
        name=data.name,
        identity=Identity(
            identifier=data.identifier,
            plan=data.plan,
            country=data.country,
            currency=data.currency,
        ),
        cart=Cart(
            items=tuple(
                CartItem(
                    sku=item.sku,
                    name=item.name,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                )
                for item in data.items
            )
        ),
        description="Custom scenario supplied with the bug report.",
    )


def scenario_from_record(record: dict[str, Any]) -> Scenario:
    identity_data = record.get("identity") or {}
    cart_data = record.get("cart") or {}
    items = tuple(
        CartItem(
            sku=str(item.get("sku", "")),
            name=str(item.get("name", "")),
            quantity=int(item.get("quantity", 1)),
            unit_price=Decimal(str(item.get("unit_price", "0"))),
        )
        for item in cart_data.get("items", [])
    )
    return Scenario(
        name=str(record.get("name", "Investigation scenario")),
        identity=Identity(
            identifier=str(identity_data.get("identifier", "unknown")),
            plan=str(identity_data.get("plan", "standard")),
            country=str(identity_data.get("country", "US")),
            currency=str(identity_data.get("currency", "USD")),
            traits=identity_data.get("traits") or {},
        ),
        cart=Cart(items=items),
        description=str(record.get("description", "")),
    )


def _baseline_outcome(result) -> ExperimentOutcome | None:
    return next(
        (
            outcome
            for outcome in result.evidence
            if outcome.config == result.baseline_config
        ),
        None,
    )


def create_investigation(
    db: Session,
    *,
    user: User,
    payload: InvestigationCreate,
    settings: Settings,
) -> Investigation:
    service = FlagsmithService(settings)
    capture = service.capture()
    snapshot = capture.snapshot
    scenario = scenario_from_payload(payload)

    investigation = Investigation(
        title=payload.title.strip(),
        bug_report=payload.bug_report.strip(),
        status="running",
        data_source=capture.data_source,
        project_name=snapshot.project_name,
        environment_name=snapshot.environment_name,
        snapshot_hash=snapshot.document_hash,
        scenario=scenario.to_dict(),
        agent_plan={},
        progress={
            "phase": "capture",
            "message": "Captured the Flagsmith configuration.",
            "percent": 10,
            "data_source": capture.data_source,
        },
        created_by_id=user.id,
    )

    snapshot_row = SnapshotModel(
        project_name=snapshot.project_name,
        environment_name=snapshot.environment_name,
        environment_api_key=snapshot.environment_api_key,
        document_hash=snapshot.document_hash,
        document=snapshot.document,
        flags=[flag.to_dict() for flag in snapshot.flags],
        feature_state_ids=snapshot.feature_state_ids,
        fetched_at=datetime.fromisoformat(snapshot.fetched_at),
    )
    investigation.snapshot = snapshot_row
    db.add(investigation)
    db.flush()

    plan = build_plan(
        bug_report=payload.bug_report,
        snapshot=snapshot,
        scenario=scenario,
        settings=settings,
        data_source=capture.data_source,
    )
    investigation.agent_plan = plan
    investigation.progress = {
        "phase": "reproduce",
        "message": "Reproducing the reported failure against the captured configuration.",
        "percent": 25,
        "data_source": capture.data_source,
    }
    audit.record(
        db,
        actor_id=user.id,
        action="investigation.created",
        resource_type="investigation",
        resource_id=investigation.id,
        detail={
            "project": snapshot.project_name,
            "environment": snapshot.environment_name,
            "data_source": capture.data_source,
            "snapshot_hash": snapshot.document_hash,
        },
    )
    db.commit()

    try:
        evaluator = LocalFlagEvaluator(
            snapshot.document,
            server_key=settings.flagsmith_server_key or "offline",
        )
        runner = ExperimentRunner(
            evaluator,
            scenario,
            budget=settings.experiment_budget,
            repeats=settings.experiment_repeats,
        )
        result = Minimiser(
            runner, exhaustive_limit=settings.exhaustive_limit
        ).minimise()
    except ScenarioNotReproducible as exc:
        return _finish_failed(
            db,
            investigation=investigation,
            plan=plan,
            status="not_reproducible",
            failed_step="reproduce",
            error=str(exc),
            user=user,
        )
    except FlakyScenarioError as exc:
        return _finish_failed(
            db,
            investigation=investigation,
            plan=plan,
            status="flaky",
            failed_step="probe",
            error=str(exc),
            user=user,
        )
    except Exception as exc:  # noqa: BLE001 - persisted as a controlled failure
        logger.exception("Investigation %s failed unexpectedly", investigation.id)
        return _finish_failed(
            db,
            investigation=investigation,
            plan=plan,
            status="failed",
            failed_step="minimise",
            error=f"{type(exc).__name__}: {exc}",
            user=user,
        )

    for sequence, outcome in enumerate(result.evidence, start=1):
        db.add(
            Experiment(
                investigation_id=investigation.id,
                sequence=sequence,
                config=dict(sorted(outcome.config.items())),
                status=outcome.status.value,
                checkout=outcome.checkout.to_dict() if outcome.checkout else None,
                duration_ms=outcome.duration_ms,
                repeats=outcome.repeats,
                error=outcome.error,
            )
        )

    baseline = _baseline_outcome(result)
    investigation.baseline = baseline.to_dict() if baseline else None

    result_payload = result.to_dict()
    result_payload.pop("evidence", None)
    investigation.result = result_payload

    proposal = choose_remediation(snapshot, result.minimal_set)
    investigation.report = build_report(
        bug_report=payload.bug_report,
        snapshot=snapshot,
        scenario=scenario,
        result=result,
        settings=settings,
        data_source=capture.data_source,
    )

    approval: Approval | None = None
    if result.minimal_set:
        approval = Approval(
            investigation_id=investigation.id,
            status="pending",
            proposal=proposal,
            risk=str(proposal.get("risk", "medium")),
            rollback=str(proposal.get("rollback", "")),
            requested_by_id=user.id,
        )
        db.add(approval)

    investigation.agent_plan = finalize_plan(
        plan, result=result, proposal=proposal
    )
    investigation.status = "completed"
    investigation.completed_at = utcnow()
    investigation.progress = {
        "phase": "awaiting_approval" if approval else "completed",
        "message": (
            "Investigation complete. A human decision is required before any "
            "Flagsmith write."
            if approval
            else "Investigation complete. No flag combination was required."
        ),
        "percent": 100,
        "experiments_run": result.experiments_run,
        "minimal_set": result.minimal_set,
        "data_source": capture.data_source,
    }

    audit.record(
        db,
        actor_id=user.id,
        action="investigation.completed",
        resource_type="investigation",
        resource_id=investigation.id,
        detail={
            "minimal_set": result.minimal_set,
            "global_minimum": result.global_minimum,
            "experiments_run": result.experiments_run,
            "approval_status": approval.status if approval else None,
        },
    )
    db.commit()

    return get_investigation(db, investigation.id) or investigation


def _finish_failed(
    db: Session,
    *,
    investigation: Investigation,
    plan: dict[str, Any],
    status: str,
    failed_step: str,
    error: str,
    user: User,
) -> Investigation:
    investigation.status = status
    investigation.error = error
    investigation.completed_at = utcnow()
    investigation.agent_plan = mark_plan_failed(
        plan, failed_step=failed_step, error=error
    )
    investigation.progress = {
        "phase": status,
        "message": error,
        "percent": 100,
        "data_source": investigation.data_source,
    }
    audit.record(
        db,
        actor_id=user.id,
        action=f"investigation.{status}",
        resource_type="investigation",
        resource_id=investigation.id,
        detail={"error": error},
    )
    db.commit()
    return get_investigation(db, investigation.id) or investigation


def get_investigation(db: Session, investigation_id: str) -> Investigation | None:
    statement = (
        select(Investigation)
        .options(
            selectinload(Investigation.snapshot),
            selectinload(Investigation.experiments),
            selectinload(Investigation.approval),
        )
        .where(Investigation.id == investigation_id)
    )
    return db.scalar(statement)


def list_investigations(
    db: Session, *, limit: int = 50
) -> list[Investigation]:
    statement = (
        select(Investigation)
        .options(selectinload(Investigation.approval))
        .order_by(Investigation.created_at.desc())
        .limit(max(1, min(limit, 200)))
    )
    return list(db.scalars(statement).all())


def decide_approval(
    db: Session,
    *,
    user: User,
    investigation: Investigation,
    decision: str,
    note: str,
    confirm: bool,
) -> Investigation:
    approval = investigation.approval
    if approval is None:
        raise ApprovalError("This investigation has no approval request.")
    if approval.status != "pending":
        raise ApprovalConflict(
            f"The approval is already '{approval.status}' and cannot be decided again."
        )
    if decision == "approve" and not confirm:
        raise ApprovalError(
            "Approving a production change requires an explicit confirmation."
        )

    approval.status = "approved" if decision == "approve" else "rejected"
    approval.decided_by_id = user.id
    approval.decided_at = utcnow()
    approval.decision_note = note or None

    audit.record(
        db,
        actor_id=user.id,
        action=f"approval.{approval.status}",
        resource_type="investigation",
        resource_id=investigation.id,
        detail={
            "flag": approval.proposal.get("flag"),
            "risk": approval.risk,
            "note": note,
        },
    )
    db.commit()
    return get_investigation(db, investigation.id) or investigation


def _capture_after_write(
    service: FlagsmithService,
    *,
    before_hash: str,
    attempts: int,
):
    after = service.capture_live()
    for attempt in range(max(0, attempts - 1)):
        if after.document_hash != before_hash:
            break
        time.sleep(0.5 * (attempt + 1))
        after = service.capture_live()
    return after


def apply_approval(
    db: Session,
    *,
    user: User,
    investigation: Investigation,
    confirm: bool,
    expected_snapshot_hash: str,
    settings: Settings,
) -> Investigation:
    if not confirm:
        raise ApprovalError(
            "Applying a Flagsmith change requires an explicit confirmation."
        )

    approval = investigation.approval
    if approval is None:
        raise ApprovalError("This investigation has no approval request.")
    if approval.status != "approved":
        raise ApprovalError(
            f"The approval is '{approval.status}'. Only an approved proposal can be applied."
        )
    if approval.applied_at is not None:
        raise ApprovalConflict("This approval has already been applied.")

    snapshot_row = investigation.snapshot
    if snapshot_row is None:
        raise ApprovalError("The investigation has no captured snapshot.")

    if investigation.data_source != "live" or settings.demo_mode:
        raise FlagsmithWriteRefused(
            "Synthetic demo data cannot be written to Flagsmith. Disable demo mode "
            "and configure live credentials."
        )

    if expected_snapshot_hash != snapshot_row.document_hash:
        raise ApprovalConflict(
            "The expected snapshot hash does not match this investigation. "
            "Refresh the approval page and try again."
        )

    proposal = approval.proposal or {}
    flag_name = proposal.get("flag")
    featurestate_id = proposal.get("featurestate_id")
    if not flag_name or not isinstance(featurestate_id, int):
        raise ApprovalError(
            "The proposal is missing a live feature-state id. Re-run the "
            "investigation against a live environment."
        )

    service = FlagsmithService(settings)
    current = service.capture_live()
    if current.document_hash != snapshot_row.document_hash:
        raise ApprovalConflict(
            "The Flagsmith configuration changed since this investigation was "
            "captured. Re-run the investigation before applying a change."
        )

    current_flag = next(
        (flag for flag in current.flags if flag.name == flag_name), None
    )
    if current_flag is None:
        raise ApprovalConflict(
            f"Flag '{flag_name}' no longer exists in the captured environment."
        )
    if not current_flag.enabled:
        raise ApprovalConflict(
            f"Flag '{flag_name}' is already disabled. Re-run the investigation."
        )

    service.update_feature_state(
        snapshot_row.environment_api_key,
        featurestate_id,
        enabled=False,
    )

    after = _capture_after_write(
        service,
        before_hash=snapshot_row.document_hash,
        attempts=settings.retest_attempts,
    )

    scenario = scenario_from_record(investigation.scenario)
    evaluator = LocalFlagEvaluator(
        after.document,
        server_key=settings.flagsmith_server_key or "offline",
    )
    runner = ExperimentRunner(
        evaluator,
        scenario,
        budget=settings.experiment_budget,
        repeats=settings.experiment_repeats,
    )
    verification = runner.baseline()
    verified_fix = verification.passed

    rollback: dict[str, Any] = {"performed": False, "error": None}
    if not verified_fix:
        try:
            service.update_feature_state(
                snapshot_row.environment_api_key,
                featurestate_id,
                enabled=True,
            )
            rollback = {"performed": True, "error": None}
        except Exception as exc:  # noqa: BLE001 - recorded in the audit trail
            logger.exception("Rollback failed for investigation %s", investigation.id)
            rollback = {"performed": False, "error": str(exc)}

    approval.applied_at = utcnow()
    approval.apply_result = {
        "flag": flag_name,
        "enabled": False,
        "featurestate_id": featurestate_id,
        "before_hash": snapshot_row.document_hash,
        "after_hash": after.document_hash,
        "hash_changed": after.document_hash != snapshot_row.document_hash,
        "verified_fix": verified_fix,
        "verification": verification.to_dict(),
        "rollback": rollback,
    }
    if verified_fix:
        approval.status = "applied"
    elif rollback["performed"]:
        approval.status = "rolled_back"
    else:
        approval.status = "verification_failed"

    audit.record(
        db,
        actor_id=user.id,
        action=(
            "approval.applied"
            if verified_fix
            else "approval.rolled_back"
            if rollback["performed"]
            else "approval.verification_failed"
        ),
        resource_type="investigation",
        resource_id=investigation.id,
        detail={
            "flag": flag_name,
            "featurestate_id": featurestate_id,
            "before_hash": snapshot_row.document_hash,
            "after_hash": after.document_hash,
            "verified_fix": verified_fix,
            "rollback": rollback,
        },
    )
    db.commit()
    return get_investigation(db, investigation.id) or investigation
