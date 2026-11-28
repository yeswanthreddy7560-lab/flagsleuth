"""Deterministic investigation engine.

The engine is authoritative. It evaluates real flag configurations, runs a
deterministic scenario, records evidence, and minimises the failure-inducing
set. No LLM output can change a pass/fail result.
"""

from app.engine.checkout import run_checkout
from app.engine.evaluator import EvaluatedFlag, EvaluationError, LocalFlagEvaluator
from app.engine.minimiser import (
    BudgetExhausted,
    FlakyScenarioError,
    MinimisationResult,
    Minimiser,
    ScenarioNotReproducible,
)
from app.engine.models import (
    Cart,
    CartItem,
    CheckoutResult,
    ExperimentOutcome,
    ExperimentStatus,
    Identity,
    Scenario,
)
from app.engine.runner import ExperimentRunner, InvestigationCancelled

__all__ = [
    "BudgetExhausted",
    "Cart",
    "CartItem",
    "CheckoutResult",
    "EvaluatedFlag",
    "EvaluationError",
    "ExperimentOutcome",
    "ExperimentRunner",
    "ExperimentStatus",
    "FlakyScenarioError",
    "Identity",
    "InvestigationCancelled",
    "LocalFlagEvaluator",
    "MinimisationResult",
    "Minimiser",
    "Scenario",
    "ScenarioNotReproducible",
    "run_checkout",
]
