from __future__ import annotations

import threading

import pytest

from app.demo.scenario import DEMO_SCENARIO
from app.engine.evaluator import EvaluatedFlag, EvaluationError, LocalFlagEvaluator
from app.engine.models import ExperimentStatus
from app.engine.runner import (
    BudgetExhausted,
    ExperimentRunner,
    InvestigationCancelled,
)


class FakeEvaluator:
    def __init__(
        self,
        flag_names: list[str],
        baseline: dict[str, bool],
        results: list[dict[str, bool]],
    ) -> None:
        self._flag_names = list(flag_names)
        self._baseline = dict(baseline)
        self._results = list(results)
        self.calls = 0

    @property
    def flag_names(self) -> list[str]:
        return list(self._flag_names)

    def baseline_config(self) -> dict[str, bool]:
        return dict(self._baseline)

    def evaluate(self, config: dict[str, bool], identity) -> dict[str, EvaluatedFlag]:
        self.calls += 1
        result = self._results[min(self.calls - 1, len(self._results) - 1)]
        return {
            name: EvaluatedFlag(enabled=bool(result.get(name, False)))
            for name in self._flag_names
        }


def test_identical_configs_are_cached(evaluator: LocalFlagEvaluator) -> None:
    runner = ExperimentRunner(evaluator, DEMO_SCENARIO, budget=10)
    config = evaluator.baseline_config()

    first = runner.run_config(config)
    second = runner.run_config(config)

    assert first is second
    assert runner.experiments_run == 1


def test_budget_is_enforced(evaluator: LocalFlagEvaluator) -> None:
    runner = ExperimentRunner(evaluator, DEMO_SCENARIO, budget=1)
    baseline = evaluator.baseline_config()

    runner.run_config(baseline)

    with pytest.raises(BudgetExhausted):
        runner.run_config({**baseline, "new_checkout": False})


def test_cancellation_is_checked_before_an_experiment(
    evaluator: LocalFlagEvaluator,
) -> None:
    event = threading.Event()
    event.set()
    runner = ExperimentRunner(evaluator, DEMO_SCENARIO, cancel_event=event)

    with pytest.raises(InvestigationCancelled):
        runner.run_config(evaluator.baseline_config())


def test_flaky_outcome_is_detected() -> None:
    names = ["new_checkout", "tax_engine_v2"]
    fake = FakeEvaluator(
        names,
        {"new_checkout": True, "tax_engine_v2": True},
        [
            {"new_checkout": True, "tax_engine_v2": True},
            {"new_checkout": False, "tax_engine_v2": False},
        ],
    )
    runner = ExperimentRunner(fake, DEMO_SCENARIO, budget=10, repeats=2)

    outcome = runner.run_config(fake.baseline_config())

    assert outcome.status == ExperimentStatus.FLAKY
    assert outcome.error is not None


def test_evaluation_error_is_reported_not_raised() -> None:
    class ErrorEvaluator(FakeEvaluator):
        def evaluate(self, config: dict[str, bool], identity) -> dict[str, EvaluatedFlag]:
            raise EvaluationError("simulated SDK failure")

    fake = ErrorEvaluator(
        ["new_checkout"],
        {"new_checkout": True},
        [{"new_checkout": True}],
    )
    runner = ExperimentRunner(fake, DEMO_SCENARIO, budget=10, repeats=2)

    outcome = runner.run_config(fake.baseline_config())

    assert outcome.status == ExperimentStatus.ERROR
    assert "simulated SDK failure" in (outcome.error or "")
