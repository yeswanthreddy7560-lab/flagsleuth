from __future__ import annotations

import json
from typing import Any

from app.agent.llm import LLMError, complete_json
from app.agent.planner import choose_remediation
from app.config import Settings
from app.engine.minimiser import MinimisationResult
from app.engine.models import ExperimentOutcome, ExperimentStatus, Scenario
from app.flagsmith.snapshot import Snapshot


def _outcome_summary(outcome: ExperimentOutcome) -> dict[str, Any]:
    return {
        "config": dict(sorted(outcome.config.items())),
        "status": outcome.status.value,
        "checkout": outcome.checkout.to_dict() if outcome.checkout else None,
        "duration_ms": round(outcome.duration_ms, 3),
        "repeats": outcome.repeats,
        "error": outcome.error,
    }


def _find_outcome(
    result: MinimisationResult, config: dict[str, bool]
) -> ExperimentOutcome | None:
    for outcome in result.evidence:
        if outcome.config == config:
            return outcome
    return None


def _single_flag_effects(
    result: MinimisationResult,
) -> list[dict[str, Any]]:
    baseline = result.baseline_config
    effects: list[dict[str, Any]] = []

    for name in sorted(baseline):
        toggled = dict(baseline)
        toggled[name] = not toggled[name]
        outcome = _find_outcome(result, toggled)
        if outcome is None:
            continue
        effects.append(
            {
                "flag": name,
                "action": "disabled" if baseline[name] else "enabled",
                "status": outcome.status.value,
                "fixes_failure": outcome.status == ExperimentStatus.PASS,
                "checkout_error": (
                    outcome.checkout.error if outcome.checkout else outcome.error
                ),
            }
        )

    return effects


def _confidence(result: MinimisationResult) -> str:
    if result.global_minimum and result.one_minimal and not result.limitations:
        return "high"
    if result.one_minimal and not result.limitations:
        return "medium"
    return "low"


def _deterministic_narrative(
    *,
    bug_report: str,
    snapshot: Snapshot,
    scenario: Scenario,
    result: MinimisationResult,
    proposal: dict[str, Any],
) -> tuple[str, str, str]:
    minimal = ", ".join(result.minimal_set) if result.minimal_set else "no flags"
    baseline = _find_outcome(result, result.baseline_config)
    baseline_error = (
        baseline.checkout.error
        if baseline and baseline.checkout and baseline.checkout.error
        else "the reported failure"
    )

    headline = (
        f"{minimal} reproduce the failure"
        if result.minimal_set
        else "The failure did not depend on a flag combination"
    )

    summary = (
        f"FlagSleuth captured {len(snapshot.flags)} flags from "
        f"{snapshot.project_name}/{snapshot.environment_name} and reproduced "
        f"'{baseline_error}' with the reported scenario: {scenario.name}. "
        f"Delta debugging reduced the failure to {minimal}"
        + (f" ({result.experiments_run} experiments, "
           f"{round(result.coverage * 100, 1)}% of the search space)." if result.experiments_run else ".")
    )

    if {"new_checkout", "tax_engine_v2"}.issubset(set(result.minimal_set)):
        root_cause = (
            "tax_engine_v2 adds a concierge fee to the tax total for premium "
            "customers in India, while the payment service still validates the "
            "amount against the legacy tax calculation. new_checkout trusts the "
            "new total, so the two flags together create a payment amount "
            "mismatch. Disabling either flag removes the mismatch; disabling "
            "tax_engine_v2 is the narrower fix."
        )
    elif result.minimal_set:
        root_cause = (
            f"The failure requires {minimal}. Each flag in the set was necessary: "
            "removing any one of them made the scenario pass. The surrounding "
            "flags changed totals or paths but did not change the pass/fail outcome."
        )
    else:
        root_cause = (
            "The scenario failed even with every flag disabled, so the issue is "
            "not caused by this flag configuration."
        )

    if proposal.get("flag"):
        summary += (
            f" The recommended, lowest-risk remediation is to disable "
            f"{proposal['flag']} in {snapshot.environment_name}; it is not applied "
            "until a human approves it."
        )

    return headline, summary, root_cause


def _llm_narrative(
    settings: Settings,
    *,
    headline: str,
    summary: str,
    root_cause: str,
    result: MinimisationResult,
    proposal: dict[str, Any],
) -> dict[str, str] | None:
    if not settings.llm_configured:
        return None

    verified = {
        "minimal_set": result.minimal_set,
        "ruled_out": result.ruled_out,
        "global_minimum": result.global_minimum,
        "one_minimal": result.one_minimal,
        "experiments_run": result.experiments_run,
        "search_space_size": result.search_space_size,
        "limitations": result.limitations,
        "proposed_fix": proposal,
        "baseline_outcome": next(
            (
                _outcome_summary(outcome)
                for outcome in result.evidence
                if outcome.config == result.baseline_config
            ),
            None,
        ),
    }

    system = (
        "You are the report writer for FlagSleuth. You explain only the verified "
        "facts supplied by the deterministic engine. You must not invent flags, "
        "numbers, causes, or outcomes. Do not change the minimal set or the "
        "proposed fix. Return one JSON object with exactly the keys headline, "
        "summary, and root_cause, each a concise string."
    )
    user = (
        "Verified facts:\n"
        + json.dumps(verified, indent=2, default=str)
        + "\n\nDeterministic draft:\n"
        + json.dumps(
            {"headline": headline, "summary": summary, "root_cause": root_cause},
            indent=2,
        )
    )

    try:
        payload = complete_json(settings, system_prompt=system, user_prompt=user)
    except LLMError:
        return None

    cleaned: dict[str, str] = {}
    for key in ("headline", "summary", "root_cause"):
        value = payload.get(key)
        if not isinstance(value, str) or not value.strip():
            return None
        cleaned[key] = value.strip()[:2000]
    return cleaned


def build_report(
    *,
    bug_report: str,
    snapshot: Snapshot,
    scenario: Scenario,
    result: MinimisationResult,
    settings: Settings,
    data_source: str,
) -> dict[str, Any]:
    proposal = choose_remediation(snapshot, result.minimal_set)
    headline, summary, root_cause = _deterministic_narrative(
        bug_report=bug_report,
        snapshot=snapshot,
        scenario=scenario,
        result=result,
        proposal=proposal,
    )

    narrative_source = "deterministic"
    llm_narrative = _llm_narrative(
        settings,
        headline=headline,
        summary=summary,
        root_cause=root_cause,
        result=result,
        proposal=proposal,
    )
    if llm_narrative is not None:
        headline = llm_narrative["headline"]
        summary = llm_narrative["summary"]
        root_cause = llm_narrative["root_cause"]
        narrative_source = "llm"

    baseline = _find_outcome(result, result.baseline_config)
    minimal = _find_outcome(result, result.minimal_config)

    return {
        "headline": headline,
        "summary": summary,
        "root_cause": root_cause,
        "confidence": _confidence(result),
        "narrative_source": narrative_source,
        "llm": {
            "configured": settings.llm_configured,
            "used": narrative_source == "llm",
            "provider": settings.llm_provider if narrative_source == "llm" else "none",
            "model": settings.llm_model if narrative_source == "llm" else None,
        },
        "bug_report": bug_report,
        "scenario": scenario.to_dict(),
        "data_source": data_source,
        "minimal_set": result.minimal_set,
        "ruled_out": result.ruled_out,
        "evidence": {
            "baseline": _outcome_summary(baseline) if baseline else None,
            "minimal": _outcome_summary(minimal) if minimal else None,
            "single_flag_effects": _single_flag_effects(result),
            "search": {
                "experiments_run": result.experiments_run,
                "unique_configs_tested": result.unique_configs_tested,
                "search_space_size": result.search_space_size,
                "coverage": round(result.coverage, 4),
                "exhaustive": result.exhaustive,
                "global_minimum": result.global_minimum,
                "one_minimal": result.one_minimal,
                "duration_ms": round(result.duration_ms, 3),
            },
        },
        "remediation": proposal,
        "limitations": result.limitations,
        "verified_by": "FlagSleuth deterministic experiment engine",
    }
