from __future__ import annotations

from typing import Any

from app.agent.planner import flag_risk
from app.flagsmith.snapshot import Snapshot
from app.models import Approval, Experiment, Investigation
from app.services.flagsmith_service import demo_flag_metadata


def experiment_out(experiment: Experiment) -> dict[str, Any]:
    return {
        "sequence": experiment.sequence,
        "config": experiment.config,
        "status": experiment.status,
        "checkout": experiment.checkout,
        "duration_ms": experiment.duration_ms,
        "repeats": experiment.repeats,
        "error": experiment.error,
        "created_at": experiment.created_at,
    }


def approval_out(approval: Approval | None) -> dict[str, Any] | None:
    if approval is None:
        return None
    return {
        "id": approval.id,
        "status": approval.status,
        "proposal": approval.proposal,
        "risk": approval.risk,
        "rollback": approval.rollback,
        "decision_note": approval.decision_note,
        "created_at": approval.created_at,
        "decided_at": approval.decided_at,
        "applied_at": approval.applied_at,
        "apply_result": approval.apply_result,
    }


def investigation_summary(investigation: Investigation) -> dict[str, Any]:
    result = investigation.result or {}
    report = investigation.report or {}
    approval = investigation.approval
    return {
        "id": investigation.id,
        "title": investigation.title,
        "status": investigation.status,
        "data_source": investigation.data_source,
        "project_name": investigation.project_name,
        "environment_name": investigation.environment_name,
        "created_at": investigation.created_at,
        "updated_at": investigation.updated_at,
        "completed_at": investigation.completed_at,
        "minimal_set": result.get("minimal_set", []),
        "confidence": report.get("confidence"),
        "approval_status": approval.status if approval else None,
    }


def investigation_detail(investigation: Investigation) -> dict[str, Any]:
    result = dict(investigation.result or {})
    result.pop("evidence", None)

    snapshot_meta: dict[str, Any] | None = None
    if investigation.snapshot is not None:
        snapshot_meta = {
            "project": {"name": investigation.snapshot.project_name},
            "environment": {"name": investigation.snapshot.environment_name},
            "document_hash": investigation.snapshot.document_hash,
            "fetched_at": investigation.snapshot.fetched_at,
            "flag_count": len(investigation.snapshot.flags or []),
            "flags": investigation.snapshot.flags,
        }

    return {
        "id": investigation.id,
        "title": investigation.title,
        "bug_report": investigation.bug_report,
        "status": investigation.status,
        "data_source": investigation.data_source,
        "project_name": investigation.project_name,
        "environment_name": investigation.environment_name,
        "snapshot_hash": investigation.snapshot_hash,
        "scenario": investigation.scenario,
        "agent_plan": investigation.agent_plan,
        "baseline": investigation.baseline,
        "result": result or None,
        "report": investigation.report,
        "progress": investigation.progress,
        "error": investigation.error,
        "created_at": investigation.created_at,
        "updated_at": investigation.updated_at,
        "completed_at": investigation.completed_at,
        "snapshot": snapshot_meta,
        "experiments": [
            experiment_out(experiment)
            for experiment in investigation.experiments
        ],
        "approval": approval_out(investigation.approval),
    }


def workspace_flags(snapshot: Snapshot) -> list[dict[str, Any]]:
    flags: list[dict[str, Any]] = []
    for flag in snapshot.flags:
        risk, _ = flag_risk(flag.name)
        metadata = demo_flag_metadata(flag.name)
        flags.append(
            {
                **flag.to_dict(),
                "risk": risk,
                "description": metadata["description"],
            }
        )
    return flags
