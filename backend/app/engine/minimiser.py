from __future__ import annotations

import itertools
import time
from collections.abc import Iterable
from dataclasses import dataclass, field

from app.engine.models import ExperimentOutcome, ExperimentStatus
from app.engine.runner import BudgetExhausted, ExperimentRunner


class ScenarioNotReproducible(RuntimeError):
    """The baseline configuration does not reproduce the reported failure."""


class FlakyScenarioError(RuntimeError):
    """Repeated runs disagreed, so minimisation would be unreliable."""


@dataclass
class MinimisationResult:
    baseline_config: dict[str, bool]
    minimal_config: dict[str, bool]
    minimal_set: list[str]
    one_minimal: bool
    global_minimum: bool
    exhaustive: bool
    search_space_size: int
    experiments_run: int
    unique_configs_tested: int
    budget: int
    coverage: float
    duration_ms: float
    evidence: list[ExperimentOutcome] = field(default_factory=list)
    ruled_out: list[str] = field(default_factory=list)
    alternate_minimal_sets: list[list[str]] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    smaller_failing_set: list[str] | None = None

    def to_dict(self) -> dict:
        return {
            "baseline_config": dict(sorted(self.baseline_config.items())),
            "minimal_config": dict(sorted(self.minimal_config.items())),
            "minimal_set": self.minimal_set,
            "one_minimal": self.one_minimal,
            "global_minimum": self.global_minimum,
            "exhaustive": self.exhaustive,
            "search_space_size": self.search_space_size,
            "experiments_run": self.experiments_run,
            "unique_configs_tested": self.unique_configs_tested,
            "budget": self.budget,
            "coverage": round(self.coverage, 4),
            "duration_ms": round(self.duration_ms, 3),
            "evidence": [outcome.to_dict() for outcome in self.evidence],
            "ruled_out": self.ruled_out,
            "alternate_minimal_sets": self.alternate_minimal_sets,
            "limitations": self.limitations,
            "smaller_failing_set": self.smaller_failing_set,
        }


class Minimiser:
    """Find a minimal set of enabled flags that reproduces the failure.

    Strategy:
    1. Reproduce the failure with the baseline configuration.
    2. Toggle each flag individually and record the effect.
    3. Run delta debugging (ddmin) over the flags that are enabled.
    4. Verify 1-minimality.
    5. If the search space is small enough, exhaustively check every smaller
       subset and every equally sized subset. Only then is the result
       described as a proven global minimum.
    """

    def __init__(
        self,
        runner: ExperimentRunner,
        *,
        exhaustive_limit: int = 256,
    ) -> None:
        self.runner = runner
        self.flag_names = list(runner.evaluator.flag_names)
        self.exhaustive_limit = max(1, exhaustive_limit)
        self._evidence: dict[tuple[tuple[str, bool], ...], ExperimentOutcome] = {}
        self._limitations: list[str] = []
        self._ddmin_state: list[str] = []
        self._started = 0.0

    def minimise(self) -> MinimisationResult:
        self._started = time.perf_counter()

        baseline = self.runner.baseline()
        self._record(baseline)
        self._guard_outcome(baseline, context="baseline")

        if not baseline.failed:
            raise ScenarioNotReproducible(
                "The baseline configuration did not reproduce the failure. "
                "FlagSleuth will not search from a non-reproducible baseline."
            )

        baseline_config = dict(baseline.config)
        self._single_toggles(baseline_config)

        enabled = [name for name in self.flag_names if baseline_config.get(name)]
        try:
            minimal_set = self._ddmin(enabled)
        except BudgetExhausted:
            minimal_set = sorted(self._ddmin_state)
            self._limitations.append(
                "The experiment budget was exhausted during delta debugging. "
                "The reported set is the smallest found so far, not a proven minimum."
            )

        minimal_set = sorted(minimal_set)
        minimal_config = {name: name in minimal_set for name in self.flag_names}

        one_minimal = self._verify_one_minimal(minimal_set)

        exhaustive = False
        global_minimum = False
        alternate_sets: list[list[str]] = []
        smaller_failing_set: list[str] | None = None

        if 2 ** len(self.flag_names) <= self.exhaustive_limit:
            try:
                smaller_failing_set = self._find_smaller_failing_set(minimal_set)
                if smaller_failing_set is None:
                    alternate_sets = self._find_alternate_minima(minimal_set)
                exhaustive = True
                global_minimum = smaller_failing_set is None and one_minimal
            except BudgetExhausted:
                self._limitations.append(
                    "The experiment budget was exhausted before exhaustive "
                    "verification completed. The result is not a proven global minimum."
                )
        else:
            self._limitations.append(
                f"The search space has {2 ** len(self.flag_names)} configurations, "
                f"above the exhaustive limit of {self.exhaustive_limit}. "
                "The result is 1-minimal but not proven globally minimal."
            )

        if not one_minimal:
            self._limitations.append(
                "A strict subset of the reported set still reproduced the failure. "
                "The search did not converge to a 1-minimal result."
            )

        if not minimal_set:
            self._limitations.append(
                "The failure reproduced with every flag disabled, so no flag "
                "combination was necessary for this scenario."
            )

        duration_ms = (time.perf_counter() - self._started) * 1000
        search_space = 2 ** len(self.flag_names)
        unique = self.runner.unique_configs_tested
        ruled_out = [name for name in self.flag_names if name not in minimal_set]

        return MinimisationResult(
            baseline_config=baseline_config,
            minimal_config=minimal_config,
            minimal_set=minimal_set,
            one_minimal=one_minimal,
            global_minimum=global_minimum,
            exhaustive=exhaustive,
            search_space_size=search_space,
            experiments_run=self.runner.experiments_run,
            unique_configs_tested=unique,
            budget=self.runner.budget,
            coverage=(unique / search_space) if search_space else 0.0,
            duration_ms=duration_ms,
            evidence=list(self._evidence.values()),
            ruled_out=ruled_out,
            alternate_minimal_sets=alternate_sets,
            limitations=list(self._limitations),
            smaller_failing_set=smaller_failing_set,
        )

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def _single_toggles(self, baseline_config: dict[str, bool]) -> None:
        for name in self.flag_names:
            config = dict(baseline_config)
            config[name] = not config[name]
            try:
                outcome = self._run(config)
            except BudgetExhausted:
                self._limitations.append(
                    "The experiment budget was exhausted during single-flag toggles."
                )
                return
            self._guard_outcome(outcome, context=f"single toggle of {name}")

    def _ddmin(self, items: Iterable[str]) -> list[str]:
        current = sorted(items)
        self._ddmin_state = list(current)

        if not current:
            return current

        granularity = 2

        while len(current) >= 2:
            subsets = self._split(current, granularity)
            reduced = False

            for subset in subsets:
                if self._test_subset(subset):
                    current = subset
                    self._ddmin_state = list(current)
                    granularity = max(granularity - 1, 2)
                    reduced = True
                    break

            if not reduced:
                for subset in subsets:
                    complement = [item for item in current if item not in subset]
                    if complement and self._test_subset(complement):
                        current = complement
                        self._ddmin_state = list(current)
                        granularity = max(granularity - 1, 2)
                        reduced = True
                        break

            if not reduced:
                if granularity >= len(current):
                    break
                granularity = min(len(current), granularity * 2)

        return current

    @staticmethod
    def _split(items: list[str], parts: int) -> list[list[str]]:
        if parts <= 1:
            return [items]
        size, remainder = divmod(len(items), parts)
        chunks: list[list[str]] = []
        start = 0
        for index in range(parts):
            chunk_size = size + (1 if index < remainder else 0)
            if chunk_size == 0:
                continue
            chunks.append(items[start : start + chunk_size])
            start += chunk_size
        return chunks

    def _test_subset(self, subset: Iterable[str]) -> bool:
        selected = set(subset)
        config = {name: name in selected for name in self.flag_names}
        outcome = self._run(config)
        self._guard_outcome(outcome, context="delta debugging")
        return outcome.failed

    def _verify_one_minimal(self, minimal_set: list[str]) -> bool:
        for name in minimal_set:
            reduced = [item for item in minimal_set if item != name]
            try:
                if self._test_subset(reduced):
                    return False
            except BudgetExhausted:
                self._limitations.append(
                    "The experiment budget was exhausted before 1-minimality "
                    "could be verified."
                )
                return False
        return True

    def _find_smaller_failing_set(self, minimal_set: list[str]) -> list[str] | None:
        for size in range(0, len(minimal_set)):
            for combination in itertools.combinations(self.flag_names, size):
                if self._test_subset(combination):
                    return sorted(combination)
        return None

    def _find_alternate_minima(self, minimal_set: list[str]) -> list[list[str]]:
        alternates: list[list[str]] = []
        reported = sorted(minimal_set)
        for combination in itertools.combinations(self.flag_names, len(minimal_set)):
            candidate = sorted(combination)
            if candidate == reported:
                continue
            if self._test_subset(combination):
                alternates.append(candidate)
        return alternates

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _run(self, config: dict[str, bool]) -> ExperimentOutcome:
        outcome = self.runner.run_config(config)
        self._record(outcome)
        return outcome

    def _record(self, outcome: ExperimentOutcome) -> None:
        key = tuple(sorted(outcome.config.items()))
        self._evidence[key] = outcome

    @staticmethod
    def _guard_outcome(outcome: ExperimentOutcome, *, context: str) -> None:
        if outcome.status == ExperimentStatus.FLAKY:
            raise FlakyScenarioError(
                f"Repeated runs disagreed during {context}. "
                "Minimisation stopped rather than reporting an unreliable minimum."
            )
        if outcome.status == ExperimentStatus.ERROR:
            raise ScenarioNotReproducible(
                f"An experiment failed to execute during {context}: {outcome.error}"
            )
        if outcome.status == ExperimentStatus.TIMEOUT:
            raise ScenarioNotReproducible(
                f"An experiment timed out during {context}."
            )
