from __future__ import annotations

import copy
from typing import Any

from app.agent.llm import LLMError, complete_json
from app.config import Settings
from app.demo.scenario import DEMO_FLAG_INDEX
from app.engine.minimiser import MinimisationResult
from app.engine.models import Scenario
from app.flagsmith.snapshot import Snapshot

RISK_ORDER = {"low": 0, "medium": 1, "high": 2}

FLOW_KEYWORDS = {
    "checkout": "checkout",
    "payment": "payment",
    "tax": "tax",
    "shipping": "shipping",
    "fraud": "fraud",
    "premium": "premium",
    "retry": "payment retry",
    "india": "India",
    "inr": "INR",
}

LOW_RISK_TOKENS = ("tax", "copy", "theme", "ui", "experiment", "banner", "tooltip")
HIGH_RISK_TOKENS = ("payment", "auth", "login", "security", "fraud", "migration", "billing")


def flag_risk(name: str) -> tuple[str, str]:
    demo = DEMO_FLAG_INDEX.get(name)
    if demo is not None:
        return demo.risk, demo.risk_rationale

    lowered = name.lower()
    if any(token in lowered for token in HIGH_RISK_TOKENS):
        return "high", "The flag name suggests a payment, auth, fraud, or data path."
    if any(token in lowered for token in LOW_RISK_TOKENS):
        return "low", "The flag name suggests a narrow presentation or pricing path."
    return "medium", "No specific risk metadata is known for this flag."


def choose_remediation(snapshot: Snapshot, minimal_set: list[str]) -> dict[str, Any]:
    """Select the lowest-risk flag from the proven minimal set.

    The selection is deterministic and never performed by the LLM.
    """
    if not minimal_set:
        return {
            "action": "none",
            "flag": None,
            "environment": snapshot.environment_name,
            "project": snapshot.project_name,
            "risk": "low",
            "risk_rationale": "No flag was required to reproduce the failure.",
            "why_this_flag": "",
            "expected_effect": "",
            "rollback": "",
            "scope": "none",
            "write_performed": False,
        }

    ranked = sorted(
        minimal_set,
        key=lambda name: (RISK_ORDER.get(flag_risk(name)[0], 9), len(name), name),
    )
    name = ranked[0]
    risk, rationale = flag_risk(name)
    flag = next((item for item in snapshot.flags if item.name == name), None)
    description = DEMO_FLAG_INDEX[name].description if name in DEMO_FLAG_INDEX else ""

    return {
        "action": "disable_flag",
        "flag": name,
        "environment": snapshot.environment_name,
        "project": snapshot.project_name,
        "current_enabled": True,
        "proposed_enabled": False,
        "featurestate_id": snapshot.feature_state_ids.get(name),
        "featurestate_uuid": flag.featurestate_uuid if flag else None,
        "risk": risk,
        "risk_rationale": rationale,
        "why_this_flag": (
            f"{name} is the lowest-risk member of the minimal failure set."
            + (f" {description}" if description else "")
        ),
        "expected_effect": (
            f"Disabling {name} removes the failing interaction while leaving the "
            "other required flag enabled. A post-approval re-capture and re-run "
            "verifies that the checkout failure no longer reproduces."
        ),
        "rollback": (
            f"Re-enable {name} in {snapshot.project_name}/"
            f"{snapshot.environment_name}. The previous state was enabled=true."
        ),
        "scope": (
            "Environment default state only. Identity and segment overrides are "
            "not modified."
        ),
        "verification_plan": [
            "Re-capture the environment document after the write.",
            "Compare the new document hash with the approved snapshot.",
            "Re-run the same deterministic scenario against the new configuration.",
            "Record the verification outcome in the approval audit trail.",
        ],
        "write_performed": False,
    }


def _deterministic_interpretation(
    bug_report: str, snapshot: Snapshot
) -> dict[str, Any]:
    lowered = bug_report.lower()
    suspected = [
        flag.name for flag in snapshot.flags if flag.name.lower() in lowered
    ]
    keywords = [label for token, label in FLOW_KEYWORDS.items() if token in lowered]
    affected_flow = keywords[0] if keywords else "checkout"

    summary = bug_report.strip()
    if len(summary) > 280:
        summary = summary[:277].rstrip() + "..."

    return {
        "summary": summary,
        "affected_flow": affected_flow,
        "suspected_flags": suspected,
        "keywords": keywords,
        "source": "deterministic",
        "confidence": "medium" if suspected else "low",
    }


def _llm_interpretation(
    settings: Settings, bug_report: str, snapshot: Snapshot
) -> dict[str, Any] | None:
    if not settings.llm_configured:
        return None

    flag_names = [flag.name for flag in snapshot.flags]
    system = (
        "You are the bug-report interpreter for FlagSleuth, a feature-flag "
        "investigation tool. You only extract structured clues from the report. "
        "You never decide whether an experiment passed or failed. Return one JSON "
        "object with keys: summary (string), affected_flow (string), "
        "suspected_flags (array of strings chosen only from the supplied flag "
        "names), keywords (array of strings), confidence (low|medium|high). "
        "Do not invent flag names. Do not claim a root cause."
    )
    user = (
        f"Bug report:\n{bug_report}\n\n"
        f"Flags in the captured environment:\n{', '.join(flag_names)}"
    )

    try:
        payload = complete_json(settings, system_prompt=system, user_prompt=user)
    except LLMError:
        return None

    allowed = set(flag_names)
    suspected = payload.get("suspected_flags")
    if not isinstance(suspected, list):
        suspected = []
    suspected = [name for name in suspected if isinstance(name, str) and name in allowed]

    keywords = payload.get("keywords")
    if not isinstance(keywords, list):
        keywords = []
    keywords = [item for item in keywords if isinstance(item, str)][:8]

    confidence = payload.get("confidence")
    if confidence not in {"low", "medium", "high"}:
        confidence = "medium"

    summary = payload.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        return None

    affected_flow = payload.get("affected_flow")
    if not isinstance(affected_flow, str) or not affected_flow.strip():
        affected_flow = "checkout"

    return {
        "summary": summary.strip()[:400],
        "affected_flow": affected_flow.strip()[:80],
        "suspected_flags": suspected,
        "keywords": keywords,
        "source": "llm",
        "confidence": confidence,
        "model": settings.llm_model,
        "provider": settings.llm_provider,
    }


def build_plan(
    *,
    bug_report: str,
    snapshot: Snapshot,
    scenario: Scenario,
    settings: Settings,
    data_source: str,
) -> dict[str, Any]:
    interpretation = _deterministic_interpretation(bug_report, snapshot)
    llm_used = False
    llm_hint = _llm_interpretation(settings, bug_report, snapshot)
    if llm_hint is not None:
        interpretation = llm_hint
        llm_used = True

    flag_index = {flag.name: flag for flag in snapshot.flags}
    suspected_details = []
    for name in interpretation.get("suspected_flags", []):
        flag = flag_index.get(name)
        risk, rationale = flag_risk(name)
        suspected_details.append(
            {
                "name": name,
                "enabled": flag.enabled if flag else None,
                "risk": risk,
                "risk_rationale": rationale,
            }
        )

    return {
        "agent": "FlagSleuth deterministic investigation planner",
        "version": 1,
        "data_source": data_source,
        "llm": {
            "configured": settings.llm_configured,
            "used": llm_used,
            "provider": settings.llm_provider if llm_used else "none",
            "model": settings.llm_model if llm_used else None,
            "role": "bug-report interpretation and narrative only",
        },
        "interpretation": interpretation,
        "suspected_flags": suspected_details,
        "scenario": scenario.to_dict(),
        "constraints": [
            "The deterministic engine is the only source of pass/fail results.",
            "Experiments never write to Flagsmith.",
            "A Flagsmith write requires a human approval and an explicit confirmation.",
            "A post-approval re-capture verifies the fix before the investigation is closed.",
        ],
        "steps": [
            {
                "id": "capture",
                "title": "Capture the real Flagsmith configuration",
                "status": "completed",
                "detail": (
                    f"{len(snapshot.flags)} flags captured from "
                    f"{snapshot.project_name}/{snapshot.environment_name} "
                    f"({data_source})."
                ),
            },
            {
                "id": "reproduce",
                "title": "Reproduce the reported failure",
                "status": "pending",
                "detail": "Run the deterministic scenario against the captured configuration.",
            },
            {
                "id": "probe",
                "title": "Probe each flag in isolation",
                "status": "pending",
                "detail": "Toggle one flag at a time and record the effect on the failure.",
            },
            {
                "id": "minimise",
                "title": "Minimise the failing combination",
                "status": "pending",
                "detail": "Use delta debugging to remove flags that are not required.",
            },
            {
                "id": "verify",
                "title": "Prove the result",
                "status": "pending",
                "detail": "Check 1-minimality and, when feasible, the entire search space.",
            },
            {
                "id": "propose",
                "title": "Prepare an approval-gated fix",
                "status": "pending",
                "detail": "Select the lowest-risk flag and require a human decision.",
            },
        ],
    }


def finalize_plan(
    plan: dict[str, Any],
    *,
    result: MinimisationResult,
    proposal: dict[str, Any],
) -> dict[str, Any]:
    finished = copy.deepcopy(plan)
    baseline = next(
        (
            outcome
            for outcome in result.evidence
            if outcome.config == result.baseline_config
        ),
        None,
    )

    details = {
        "reproduce": (
            f"Baseline reproduced: {baseline.checkout.error}."
            if baseline and baseline.checkout and baseline.checkout.error
            else "Baseline reproduced the reported failure."
        ),
        "probe": (
            f"{len(result.ruled_out)} flags were ruled out by single-flag toggles."
        ),
        "minimise": (
            f"Delta debugging converged on {len(result.minimal_set)} flag(s): "
            f"{', '.join(result.minimal_set) or '(none)'}."
        ),
        "verify": (
            "The result is a proven global minimum across all "
            f"{result.search_space_size} configurations."
            if result.global_minimum and result.exhaustive
            else "The result is 1-minimal but not proven globally minimal."
        ),
        "propose": (
            f"Proposed disabling {proposal.get('flag')} "
            f"(risk: {proposal.get('risk')}). Awaiting human approval."
        ),
    }

    for step in finished.get("steps", []):
        if step["id"] in details:
            step["status"] = "completed"
            step["detail"] = details[step["id"]]

    finished["outcome"] = {
        "minimal_set": result.minimal_set,
        "global_minimum": result.global_minimum,
        "one_minimal": result.one_minimal,
        "experiments_run": result.experiments_run,
        "coverage": round(result.coverage, 4),
        "proposed_flag": proposal.get("flag"),
    }
    return finished


def mark_plan_failed(
    plan: dict[str, Any], *, failed_step: str, error: str
) -> dict[str, Any]:
    finished = copy.deepcopy(plan)
    seen = False
    for step in finished.get("steps", []):
        if step["id"] == failed_step:
            step["status"] = "failed"
            step["detail"] = error
            seen = True
        elif not seen and step.get("status") == "pending":
            step["status"] = "completed"
    finished["outcome"] = {"error": error, "failed_step": failed_step}
    return finished
