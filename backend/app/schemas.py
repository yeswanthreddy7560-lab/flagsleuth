from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def _normalise_email(cls, value: str) -> str:
        return value.strip().lower()


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    role: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


# ---------------------------------------------------------------------------
# Flags / workspace
# ---------------------------------------------------------------------------


class FlagOut(BaseModel):
    name: str
    enabled: bool
    value: Any = None
    feature_type: str = "STANDARD"
    feature_id: int | None = None
    featurestate_uuid: str | None = None
    risk: str = "medium"
    description: str = ""


class InvestigationSummaryOut(BaseModel):
    id: str
    title: str
    status: str
    data_source: str
    project_name: str
    environment_name: str
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None
    minimal_set: list[str] = Field(default_factory=list)
    confidence: str | None = None
    approval_status: str | None = None


class WorkspaceOut(BaseModel):
    connected: bool
    data_source: Literal["live", "synthetic", "unavailable"]
    project: str
    environment: str
    flags: list[FlagOut] = Field(default_factory=list)
    document_hash: str | None = None
    fetched_at: datetime | None = None
    flagsmith_configured: bool = False
    demo_mode: bool = False
    llm_configured: bool = False
    message: str | None = None
    recent_investigations: list[InvestigationSummaryOut] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Investigations
# ---------------------------------------------------------------------------


class CartItemIn(BaseModel):
    sku: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=200)
    quantity: int = Field(ge=1, le=99)
    unit_price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class ScenarioIn(BaseModel):
    name: str = Field(default="Custom scenario", min_length=3, max_length=200)
    identifier: str = Field(min_length=1, max_length=200)
    plan: str = Field(min_length=1, max_length=80)
    country: str = Field(min_length=2, max_length=2)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    items: list[CartItemIn] = Field(min_length=1, max_length=20)

    @field_validator("country")
    @classmethod
    def _upper_country(cls, value: str) -> str:
        return value.upper()


class InvestigationCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    bug_report: str = Field(min_length=10, max_length=5000)
    scenario: ScenarioIn | None = None


class ExperimentOut(BaseModel):
    sequence: int
    config: dict[str, bool]
    status: str
    checkout: dict[str, Any] | None = None
    duration_ms: float
    repeats: int
    error: str | None = None
    created_at: datetime


class ApprovalOut(BaseModel):
    id: int
    status: str
    proposal: dict[str, Any]
    risk: str
    rollback: str
    decision_note: str | None = None
    created_at: datetime
    decided_at: datetime | None = None
    applied_at: datetime | None = None
    apply_result: dict[str, Any] | None = None


class InvestigationDetailOut(BaseModel):
    id: str
    title: str
    bug_report: str
    status: str
    data_source: str
    project_name: str
    environment_name: str
    snapshot_hash: str | None = None
    scenario: dict[str, Any]
    agent_plan: dict[str, Any]
    baseline: dict[str, Any] | None = None
    result: dict[str, Any] | None = None
    report: dict[str, Any] | None = None
    progress: dict[str, Any]
    error: str | None = None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None
    snapshot: dict[str, Any] | None = None
    experiments: list[ExperimentOut] = Field(default_factory=list)
    approval: ApprovalOut | None = None


class ApprovalDecision(BaseModel):
    decision: Literal["approve", "reject"]
    note: str = Field(default="", max_length=2000)
    confirm: bool = False

    @field_validator("note")
    @classmethod
    def _strip_note(cls, value: str) -> str:
        return value.strip()


class ApprovalApply(BaseModel):
    confirm: bool = False
    expected_snapshot_hash: str = Field(min_length=64, max_length=64)


class ApprovalApplyOut(BaseModel):
    status: str
    message: str
    apply_result: dict[str, Any]


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


class HealthOut(BaseModel):
    status: str
    app: str
    environment: str
    database: str
    flagsmith_configured: bool
    demo_mode: bool
    llm_configured: bool
