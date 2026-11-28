from __future__ import annotations

import pytest

from app.demo.scenario import DEMO_IDENTITY
from app.engine.evaluator import EvaluationError, LocalFlagEvaluator


def test_baseline_config_reflects_the_document(evaluator: LocalFlagEvaluator) -> None:
    config = evaluator.baseline_config()

    assert len(config) == 6
    assert config["new_checkout"] is True
    assert config["tax_engine_v2"] is True
    assert config["payment_retries"] is False


def test_candidate_config_is_evaluated_by_the_official_sdk(
    evaluator: LocalFlagEvaluator,
) -> None:
    flags = evaluator.evaluate(
        {"new_checkout": False, "tax_engine_v2": False},
        DEMO_IDENTITY,
    )

    assert flags["new_checkout"].enabled is False
    assert flags["tax_engine_v2"].enabled is False
    assert flags["premium_features"].enabled is True
    assert len(flags) == 6


def test_unknown_flags_are_rejected(evaluator: LocalFlagEvaluator) -> None:
    with pytest.raises(EvaluationError, match="Unknown flag"):
        evaluator.evaluate({"invented_flag": True}, DEMO_IDENTITY)


def test_flag_names_are_stable(evaluator: LocalFlagEvaluator) -> None:
    assert evaluator.flag_names == [
        "new_checkout",
        "tax_engine_v2",
        "premium_features",
        "payment_retries",
        "express_shipping",
        "fraud_check_v2",
    ]
