from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from app.engine.models import Cart, CartItem, Identity, Scenario


@dataclass(frozen=True)
class DemoFlag:
    name: str
    default_enabled: bool
    description: str
    risk: str = "medium"
    risk_rationale: str = ""


DEMO_FLAGS: tuple[DemoFlag, ...] = (
    DemoFlag(
        "new_checkout",
        True,
        "Routes customers through the rebuilt checkout flow.",
        risk="medium",
        risk_rationale=(
            "Disabling it reverts the entire checkout experience to the legacy "
            "flow, which is broader than the tax-specific fix."
        ),
    ),
    DemoFlag(
        "tax_engine_v2",
        True,
        "Calculates tax with the new jurisdiction engine.",
        risk="low",
        risk_rationale=(
            "Disabling it falls back to the established legacy tax engine; "
            "only the new concierge-fee path is removed."
        ),
    ),
    DemoFlag(
        "premium_features",
        True,
        "Grants premium customers free shipping and concierge handling.",
        risk="medium",
        risk_rationale="Changes premium benefits and shipping totals.",
    ),
    DemoFlag(
        "payment_retries",
        False,
        "Retries a declined payment once with the same amount.",
        risk="low",
        risk_rationale="Adds a bounded retry; it does not alter the amount.",
    ),
    DemoFlag(
        "express_shipping",
        True,
        "Offers express delivery at checkout.",
        risk="low",
        risk_rationale="Changes delivery price and speed only.",
    ),
    DemoFlag(
        "fraud_check_v2",
        True,
        "Runs the newer fraud scoring pass before authorisation.",
        risk="high",
        risk_rationale="Disabling a fraud control weakens transaction safety.",
    ),
)

DEMO_FLAG_INDEX: dict[str, DemoFlag] = {flag.name: flag for flag in DEMO_FLAGS}

DEMO_IDENTITY = Identity(
    identifier="priya.premium@example.com",
    plan="premium",
    country="IN",
    currency="INR",
    traits={"loyalty_tier": "gold", "device": "android"},
)

DEMO_CART = Cart(
    items=(
        CartItem(
            sku="SKU-1001",
            name="Merino travel jacket",
            quantity=1,
            unit_price=Decimal("3200.00"),
        ),
        CartItem(
            sku="SKU-2044",
            name="Packable daypack",
            quantity=1,
            unit_price=Decimal("1300.00"),
        ),
    )
)

DEMO_SCENARIO = Scenario(
    name="Premium customer checkout in India",
    identity=DEMO_IDENTITY,
    cart=DEMO_CART,
    description=(
        "A premium customer in India completes checkout with a two-item cart. "
        "The scenario is deterministic and uses synthetic data only."
    ),
)


def build_synthetic_document(states: dict[str, bool] | None = None) -> dict[str, Any]:
    """Build a schema-valid environment document for offline tests and demos.

    This is never presented as live Flagsmith data. The live path fetches the
    real environment document through the Management API.
    """
    resolved = states or {flag.name: flag.default_enabled for flag in DEMO_FLAGS}
    feature_states: list[dict[str, Any]] = []

    for index, flag in enumerate(DEMO_FLAGS, start=1):
        feature_states.append(
            {
                "feature": {
                    "id": index,
                    "name": flag.name,
                    "type": "STANDARD",
                },
                "enabled": bool(resolved.get(flag.name, flag.default_enabled)),
                "feature_state_value": None,
                "featurestate_uuid": f"00000000-0000-0000-0000-{index:012d}",
                "feature_segment": None,
                "multivariate_feature_state_values": [],
            }
        )

    return {
        "api_key": "synthetic-offline-document",
        "name": "staging",
        "project": {"segments": []},
        "feature_states": feature_states,
        "identity_overrides": [],
    }
