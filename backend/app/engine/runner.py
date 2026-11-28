from __future__ import annotations

import threading
import time
from collections.abc import Mapping

from app.engine.checkout import run_checkout
from app.engine.evaluator import EvaluationError, LocalFlagEvaluator
from app.engine.models import ExperimentOutcome, ExperimentStatus, Scenario


class InvestigationCancelled(RuntimeError):
    """The investigation was cancelled by the user."""


class BudgetExhausted(RuntimeError):
    """The experiment budget was exhausted before the search completed."""


class ExperimentRunner:
    """Execute candidate configurations with caching, repeats, and a budget."""

    def __init__(
        self,
        evaluator: LocalFlagEvaluator,
        scenario: Scenario,
        *,
        budget: int = 64,
        repeats: int = 2,
        cancel_event: threading.Event | None = None,
    ) -> None:
        self.evaluator = evaluator
        self.scenario = scenario
        self.budget = max(1, budget)
        self.repeats = max(1, repeats)
        self.cancel_event = cancel_event or threading.Event()
        self.experiments_run = 0
        self._cache: dict[tuple[tuple[str, bool], ...], ExperimentOutcome] = {}

    @property
    def unique_configs_tested(self) -> int:
        return len(self._cache)

    def baseline(self) -> ExperimentOutcome:
        baseline = self.evaluator.baseline_config()
        outcome = self.run_config(baseline)
        return outcome

    def run_config(self, config: Mapping[str, bool]) -> ExperimentOutcome:
        normalized = {name: bool(enabled) for name, enabled in config.items()}
        key = tuple(sorted(normalized.items()))

        if key in self._cache:
            return self._cache[key]

        if self.cancel_event.is_set():
            raise InvestigationCancelled("Investigation cancelled before the next experiment.")

        if self.experiments_run >= self.budget:
            raise BudgetExhausted(
                f"Experiment budget of {self.budget} unique configurations exhausted."
            )

        started = time.perf_counter()
        statuses: list[bool] = []
        checkout = None
        error: str | None = None

        for _ in range(self.repeats):
            if self.cancel_event.is_set():
                raise InvestigationCancelled("Investigation cancelled during an experiment.")
            try:
                evaluated = self.evaluator.evaluate(normalized, self.scenario.identity)
                resolved = {
                    name: flag.enabled for name, flag in evaluated.items()
                }
                checkout = run_checkout(resolved, self.scenario.identity, self.scenario.cart)
                statuses.append(checkout.ok)
            except EvaluationError as exc:
                error = str(exc)
                break

        duration_ms = (time.perf_counter() - started) * 1000
        self.experiments_run += 1

        if error is not None:
            outcome = ExperimentOutcome(
                config=normalized,
                status=ExperimentStatus.ERROR,
                checkout=None,
                duration_ms=duration_ms,
                repeats=self.repeats,
                error=error,
            )
        elif not statuses:
            outcome = ExperimentOutcome(
                config=normalized,
                status=ExperimentStatus.ERROR,
                checkout=None,
                duration_ms=duration_ms,
                repeats=self.repeats,
                error="No evaluation result was produced.",
            )
        elif all(not ok for ok in statuses):
            outcome = ExperimentOutcome(
                config=normalized,
                status=ExperimentStatus.FAIL,
                checkout=checkout,
                duration_ms=duration_ms,
                repeats=len(statuses),
            )
        elif all(ok for ok in statuses):
            outcome = ExperimentOutcome(
                config=normalized,
                status=ExperimentStatus.PASS,
                checkout=checkout,
                duration_ms=duration_ms,
                repeats=len(statuses),
            )
        else:
            outcome = ExperimentOutcome(
                config=normalized,
                status=ExperimentStatus.FLAKY,
                checkout=checkout,
                duration_ms=duration_ms,
                repeats=len(statuses),
                error="Repeated runs disagreed on the checkout outcome.",
            )

        self._cache[key] = outcome
        return outcome
