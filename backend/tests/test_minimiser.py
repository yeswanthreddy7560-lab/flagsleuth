from __future__ import annotations

import pytest

from app.demo.scenario import DEMO_SCENARIO, build_synthetic_document
from app.engine.evaluator import LocalFlagEvaluator
from app.engine.minimiser import (
    FlakyScenarioError,
    Minimiser,
    ScenarioNotReproducible,
)
from app.engine.models import ExperimentOutcome, ExperimentStatus
from app.engine.runner import ExperimentRunner


def make_minimiser(document: dict | None = None, budget: int = 128) -> Minimiser:
    evaluator = LocalFlagEvaluator(document or build_synthetic_document())
    runner = ExperimentRunner(evaluator, DEMO_SCENARIO, budget=budget, repeats=2)
    return Minimiser(runner, exhaustive_limit=256)


def test_finds_the_two_flag_interaction() -> None:
    result = make_minimiser().minimise()

    assert result.minimal_set == ["new_checkout", "tax_engine_v2"]
    assert result.minimal_config["new_checkout"] is True
    assert result.minimal_config["tax_engine_v2"] is True
    assert result.minimal_config["premium_features"] is False
    assert result.one_minimal is True
    assert result.global_minimum is True
    assert result.exhaustive is True
    assert result.experiments_run > 10
    assert result.limitations == []
    assert result.alternate_minimal_sets == []
    assert result.smaller_failing_set is None


def test_ruled_out_flags_are_reported() -> None:
    result = make_minimiser().minimise()

    assert set(result.ruled_out) == {
        "premium_features",
        "payment_retries",
        "express_shipping",
        "fraud_check_v2",
    }


def test_evidence_contains_baseline_and_toggles() -> None:
    result = make_minimiser().minimise()
    statuses = {outcome.status for outcome in result.evidence}

    assert ExperimentStatus.FAIL in statuses
    assert ExperimentStatus.PASS in statuses
    assert len(result.evidence) >= 15


def test_non_reproducible_baseline_is_rejected() -> None:
    document = build_synthetic_document({"new_checkout": False})

    with pytest.raises(ScenarioNotReproducible):
        make_minimiser(document).minimise()


def test_budget_exhaustion_is_reported_honestly() -> None:
    result = make_minimiser(budget=2).minimise()

    assert result.limitations
    assert result.global_minimum is False
    assert result.exhaustive is False


def test_flaky_scenario_aborts_minimisation() -> None:
    class StubEvaluator:
        flag_names = ["alpha", "beta"]

        def baseline_config(self) -> dict[str, bool]:
            return {"alpha": True, "beta": True}

    class StubRunner:
        evaluator = StubEvaluator()
        budget = 10
        experiments_run = 0
        unique_configs_tested = 0

        def baseline(self) -> ExperimentOutcome:
            return ExperimentOutcome(
                config={"alpha": True, "beta": True},
                status=ExperimentStatus.FAIL,
                checkout=None,
                duration_ms=1.0,
            )

        def run_config(self, config: dict[str, bool]) -> ExperimentOutcome:
            return ExperimentOutcome(
                config=dict(config),
                status=ExperimentStatus.FLAKY,
                checkout=None,
                duration_ms=1.0,
                error="repeated runs disagreed",
            )

    with pytest.raises(FlakyScenarioError):
        Minimiser(StubRunner()).minimise()  # type: ignore[arg-type]
