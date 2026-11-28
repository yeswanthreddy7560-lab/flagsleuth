from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from typing import Any


def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Identity:
    identifier: str
    plan: str
    country: str
    currency: str = "INR"
    traits: Mapping[str, Any] = field(default_factory=dict)

    def to_traits(self) -> dict[str, Any]:
        traits = {
            "plan": self.plan,
            "country": self.country,
            "currency": self.currency,
        }
        traits.update(dict(self.traits))
        return traits


@dataclass(frozen=True)
class CartItem:
    sku: str
    name: str
    quantity: int
    unit_price: Decimal


@dataclass(frozen=True)
class Cart:
    items: tuple[CartItem, ...]

    @property
    def subtotal(self) -> Decimal:
        total = sum(
            (item.unit_price * item.quantity for item in self.items),
            start=Decimal("0"),
        )
        return money(total)


@dataclass(frozen=True)
class Scenario:
    name: str
    identity: Identity
    cart: Cart
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "identity": {
                "identifier": self.identity.identifier,
                "plan": self.identity.plan,
                "country": self.identity.country,
                "currency": self.identity.currency,
                "traits": dict(self.identity.to_traits()),
            },
            "cart": {
                "subtotal": str(self.cart.subtotal),
                "items": [
                    {
                        "sku": item.sku,
                        "name": item.name,
                        "quantity": item.quantity,
                        "unit_price": str(item.unit_price),
                    }
                    for item in self.cart.items
                ],
            },
        }


@dataclass(frozen=True)
class CheckoutResult:
    ok: bool
    error: str | None
    subtotal: Decimal
    tax: Decimal
    shipping: Decimal
    total: Decimal
    steps: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "error": self.error,
            "subtotal": str(self.subtotal),
            "tax": str(self.tax),
            "shipping": str(self.shipping),
            "total": str(self.total),
            "steps": list(self.steps),
        }


class ExperimentStatus(StrEnum):
    FAIL = "fail"
    PASS = "pass"
    FLAKY = "flaky"
    TIMEOUT = "timeout"
    ERROR = "error"
    CANCELLED = "cancelled"


@dataclass
class ExperimentOutcome:
    config: dict[str, bool]
    status: ExperimentStatus
    checkout: CheckoutResult | None
    duration_ms: float
    repeats: int = 1
    error: str | None = None

    @property
    def failed(self) -> bool:
        return self.status == ExperimentStatus.FAIL

    @property
    def passed(self) -> bool:
        return self.status == ExperimentStatus.PASS

    def to_dict(self) -> dict[str, Any]:
        return {
            "config": dict(sorted(self.config.items())),
            "status": self.status.value,
            "checkout": self.checkout.to_dict() if self.checkout else None,
            "duration_ms": round(self.duration_ms, 3),
            "repeats": self.repeats,
            "error": self.error,
        }
