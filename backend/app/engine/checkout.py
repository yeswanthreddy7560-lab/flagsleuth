"""Deterministic checkout simulation used as the investigation's oracle.

The bug is intentionally realistic: the new checkout flow trusts the tax
engine v2 total, while the payment service still validates the amount against
the legacy tax calculation. For premium customers in India, tax engine v2 adds
a concierge fee, so the two totals diverge and payment authorisation fails.

The failure therefore requires exactly two flags: new_checkout and
tax_engine_v2. Other flags change the total but not the pass/fail outcome,
which is what makes this a useful minimisation target.
"""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal

from app.engine.models import Cart, CheckoutResult, Identity, money

BASE_SHIPPING = Decimal("99.00")
EXPRESS_SHIPPING = Decimal("249.00")
TAX_RATE = Decimal("0.18")
CONCIERGE_FEE = Decimal("5000.00")

REQUIRED_FLAGS = (
    "new_checkout",
    "tax_engine_v2",
    "premium_features",
    "payment_retries",
    "express_shipping",
    "fraud_check_v2",
)


def run_checkout(
    flags: Mapping[str, bool],
    identity: Identity,
    cart: Cart,
) -> CheckoutResult:
    """Run the checkout scenario against a resolved flag configuration.

    ``flags`` must contain resolved enabled states. Missing flags default to
    False, mirroring a safe SDK default.
    """
    new_checkout = bool(flags.get("new_checkout", False))
    tax_engine_v2 = bool(flags.get("tax_engine_v2", False))
    premium_features = bool(flags.get("premium_features", False))
    payment_retries = bool(flags.get("payment_retries", False))
    express_shipping = bool(flags.get("express_shipping", False))
    fraud_check_v2 = bool(flags.get("fraud_check_v2", False))

    steps: list[str] = ["checkout:new" if new_checkout else "checkout:legacy"]

    if express_shipping:
        shipping = EXPRESS_SHIPPING
        steps.append("shipping:express")
    else:
        shipping = BASE_SHIPPING
        steps.append("shipping:standard")

    if premium_features and identity.plan == "premium":
        shipping = Decimal("0.00")
        steps.append("shipping:premium_free")

    legacy_tax = money(cart.subtotal * TAX_RATE)
    tax = legacy_tax

    if tax_engine_v2:
        steps.append("tax:v2")
        if identity.plan == "premium" and identity.country == "IN":
            tax = money(tax + CONCIERGE_FEE)
            steps.append("tax:concierge_fee_applied")
    else:
        steps.append("tax:legacy")

    total = money(cart.subtotal + tax + shipping)
    expected_total = money(cart.subtotal + legacy_tax + shipping)

    if fraud_check_v2:
        steps.append("fraud:v2_clear")

    if payment_retries:
        steps.append("payment:retry_enabled")

    if new_checkout and total != expected_total:
        steps.append("payment:amount_mismatch")
        if payment_retries:
            steps.append("payment:retry_same_amount")
        return CheckoutResult(
            ok=False,
            error="payment_amount_mismatch",
            subtotal=cart.subtotal,
            tax=tax,
            shipping=shipping,
            total=total,
            steps=tuple(steps),
        )

    steps.append("payment:authorized")
    return CheckoutResult(
        ok=True,
        error=None,
        subtotal=cart.subtotal,
        tax=tax,
        shipping=shipping,
        total=total,
        steps=tuple(steps),
    )
