from __future__ import annotations

from decimal import Decimal

from app.demo.scenario import DEMO_CART, DEMO_FLAGS, DEMO_IDENTITY
from app.engine.checkout import run_checkout
from app.engine.models import Identity


def baseline_flags(**overrides: bool) -> dict[str, bool]:
    flags = {flag.name: flag.default_enabled for flag in DEMO_FLAGS}
    flags.update(overrides)
    return flags


def test_baseline_reproduces_the_failure() -> None:
    result = run_checkout(baseline_flags(), DEMO_IDENTITY, DEMO_CART)

    assert result.ok is False
    assert result.error == "payment_amount_mismatch"
    assert "tax:concierge_fee_applied" in result.steps
    assert "payment:amount_mismatch" in result.steps


def test_disabling_either_required_flag_fixes_the_failure() -> None:
    for flag in ("new_checkout", "tax_engine_v2"):
        result = run_checkout(baseline_flags(**{flag: False}), DEMO_IDENTITY, DEMO_CART)
        assert result.ok is True, flag
        assert result.error is None


def test_unrelated_flags_do_not_change_the_outcome() -> None:
    for flag in ("premium_features", "express_shipping", "fraud_check_v2"):
        result = run_checkout(baseline_flags(**{flag: False}), DEMO_IDENTITY, DEMO_CART)
        assert result.ok is False, flag

    result = run_checkout(baseline_flags(payment_retries=True), DEMO_IDENTITY, DEMO_CART)
    assert result.ok is False
    assert "payment:retry_same_amount" in result.steps


def test_identity_traits_are_part_of_the_failure_condition() -> None:
    standard_india = Identity(
        identifier="standard.india@example.com",
        plan="standard",
        country="IN",
    )
    premium_us = Identity(
        identifier="premium.us@example.com",
        plan="premium",
        country="US",
        currency="USD",
    )

    assert run_checkout(baseline_flags(), standard_india, DEMO_CART).ok is True
    assert run_checkout(baseline_flags(), premium_us, DEMO_CART).ok is True


def test_checkout_is_deterministic_and_totals_are_exact() -> None:
    first = run_checkout(baseline_flags(), DEMO_IDENTITY, DEMO_CART)
    second = run_checkout(baseline_flags(), DEMO_IDENTITY, DEMO_CART)

    assert first == second
    assert first.subtotal == Decimal("4500.00")
    assert first.tax == Decimal("5810.00")
    assert first.shipping == Decimal("0.00")
    assert first.total == Decimal("10310.00")
