from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from app.db import Base


class UTCDateTime(TypeDecorator):
    """Store UTC and always return timezone-aware datetimes.

    SQLite drops timezone information. Without this decorator, API responses
    would serialize naive timestamps and browsers would interpret them as local
    time. PostgreSQL already returns aware values; this normalizes both.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: object) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            value = value.replace(tzinfo=UTC)
        return value.astimezone(UTC)

    def process_result_value(
        self, value: datetime | None, dialect: object
    ) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_id() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(32), default="engineer")
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow
    )


class Investigation(Base):
    __tablename__ = "investigations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    title: Mapped[str] = mapped_column(String(200))
    bug_report: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="queued", index=True)
    data_source: Mapped[str] = mapped_column(String(16), default="live")

    project_name: Mapped[str] = mapped_column(String(200), default="")
    environment_name: Mapped[str] = mapped_column(String(200), default="")
    snapshot_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)

    scenario: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    agent_plan: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    baseline: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    report: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    progress: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow, onupdate=utcnow
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime, nullable=True
    )

    snapshot: Mapped[Snapshot | None] = relationship(
        back_populates="investigation", cascade="all, delete-orphan", uselist=False
    )
    experiments: Mapped[list[Experiment]] = relationship(
        back_populates="investigation",
        cascade="all, delete-orphan",
        order_by="Experiment.sequence",
    )
    approval: Mapped[Approval | None] = relationship(
        back_populates="investigation", cascade="all, delete-orphan", uselist=False
    )


class Snapshot(Base):
    __tablename__ = "snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    investigation_id: Mapped[str] = mapped_column(
        ForeignKey("investigations.id"), unique=True, index=True
    )
    project_name: Mapped[str] = mapped_column(String(200))
    environment_name: Mapped[str] = mapped_column(String(200))
    environment_api_key: Mapped[str] = mapped_column(String(200))
    document_hash: Mapped[str] = mapped_column(String(64))
    document: Mapped[dict[str, Any]] = mapped_column(JSON)
    flags: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    feature_state_ids: Mapped[dict[str, int]] = mapped_column(JSON, default=dict)
    fetched_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow
    )

    investigation: Mapped[Investigation] = relationship(back_populates="snapshot")


class Experiment(Base):
    __tablename__ = "experiments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    investigation_id: Mapped[str] = mapped_column(
        ForeignKey("investigations.id"), index=True
    )
    sequence: Mapped[int] = mapped_column(Integer)
    config: Mapped[dict[str, bool]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(32))
    checkout: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    duration_ms: Mapped[float] = mapped_column(Float, default=0.0)
    repeats: Mapped[int] = mapped_column(Integer, default=1)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow
    )

    investigation: Mapped[Investigation] = relationship(back_populates="experiments")


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    investigation_id: Mapped[str] = mapped_column(
        ForeignKey("investigations.id"), unique=True, index=True
    )
    status: Mapped[str] = mapped_column(String(32), default="pending")
    proposal: Mapped[dict[str, Any]] = mapped_column(JSON)
    risk: Mapped[str] = mapped_column(String(32), default="medium")
    rollback: Mapped[str] = mapped_column(Text, default="")
    requested_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    decided_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    decision_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow
    )
    decided_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime, nullable=True
    )
    applied_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime, nullable=True
    )
    apply_result: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    investigation: Mapped[Investigation] = relationship(back_populates="approval")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(100), index=True)
    resource_type: Mapped[str] = mapped_column(String(50))
    resource_id: Mapped[str] = mapped_column(String(100))
    detail: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utcnow
    )
