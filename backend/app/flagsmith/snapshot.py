from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

REDACTED = "[redacted]"


def canonical_json(value: Any) -> str:
    """Stable JSON serialization used for hashing and comparisons."""
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )


def document_hash(document: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(document).encode("utf-8")).hexdigest()


def sanitize_environment_document(document: dict[str, Any]) -> dict[str, Any]:
    """Return a deep copy safe to persist and display.

    The environment document contains the environment api_key. It is an
    identifier rather than a server key, but there is no reason to retain it
    in snapshots, reports, or API responses.
    """
    sanitized = copy.deepcopy(document)
    if "api_key" in sanitized:
        sanitized["api_key"] = REDACTED
    return sanitized


@dataclass(frozen=True)
class FlagSummary:
    name: str
    enabled: bool
    value: Any
    feature_type: str
    feature_id: int | None = None
    featurestate_uuid: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "enabled": self.enabled,
            "value": self.value,
            "feature_type": self.feature_type,
            "feature_id": self.feature_id,
            "featurestate_uuid": self.featurestate_uuid,
        }


def extract_flags(document: dict[str, Any]) -> list[FlagSummary]:
    """Extract the environment-level flag states from an environment document."""
    flags: list[FlagSummary] = []

    for state in document.get("feature_states", []) or []:
        feature = state.get("feature") or {}
        flags.append(
            FlagSummary(
                name=str(feature.get("name", "unknown")),
                enabled=bool(state.get("enabled")),
                value=state.get("feature_state_value"),
                feature_type=str(feature.get("type", "STANDARD")),
                feature_id=feature.get("id"),
                featurestate_uuid=state.get("featurestate_uuid"),
            )
        )

    return sorted(flags, key=lambda flag: flag.name.lower())


def extract_feature_state_ids(
    feature_states: list[dict[str, Any]] | None,
) -> dict[str, int]:
    """Map flag name -> numeric environment feature-state id.

    The environment document only carries a UUID. The Management API
    featurestates endpoint carries the numeric id required by the PATCH
    endpoint used after human approval. Segment overrides are ignored: the
    approval targets the environment default state only.
    """
    mapping: dict[str, int] = {}

    for state in feature_states or []:
        if state.get("feature_segment") is not None:
            continue
        if state.get("identity") is not None:
            continue
        feature = state.get("feature") or {}
        name = feature.get("name")
        state_id = state.get("id")
        if isinstance(name, str) and isinstance(state_id, int):
            mapping[name] = state_id

    return mapping


@dataclass
class Snapshot:
    project_id: int | None
    project_name: str
    environment_id: int | None
    environment_name: str
    environment_api_key: str
    document: dict[str, Any]
    document_hash: str
    fetched_at: str
    flags: list[FlagSummary] = field(default_factory=list)
    feature_state_ids: dict[str, int] = field(default_factory=dict)

    def to_artifact(self) -> dict[str, Any]:
        """Full local artifact. Never served to the browser."""
        return {
            "project": {"id": self.project_id, "name": self.project_name},
            "environment": {
                "id": self.environment_id,
                "name": self.environment_name,
            },
            "fetched_at": self.fetched_at,
            "document_hash": self.document_hash,
            "flag_count": len(self.flags),
            "flags": [flag.to_dict() for flag in self.flags],
            "feature_state_ids": dict(sorted(self.feature_state_ids.items())),
            "document": self.document,
        }

    def to_metadata(self) -> dict[str, Any]:
        """Metadata safe to display in the UI."""
        return {
            "project": {"id": self.project_id, "name": self.project_name},
            "environment": {
                "id": self.environment_id,
                "name": self.environment_name,
            },
            "fetched_at": self.fetched_at,
            "document_hash": self.document_hash,
            "flag_count": len(self.flags),
            "flags": [flag.to_dict() for flag in self.flags],
        }


def build_snapshot(
    project: dict[str, Any],
    environment: dict[str, Any],
    document: dict[str, Any],
    feature_states: list[dict[str, Any]] | None = None,
) -> Snapshot:
    sanitized = sanitize_environment_document(document)
    digest = document_hash(sanitized)
    flags = extract_flags(sanitized)
    state_ids = extract_feature_state_ids(feature_states)

    return Snapshot(
        project_id=project.get("id"),
        project_name=str(project.get("name", "unknown")),
        environment_id=environment.get("id"),
        environment_name=str(environment.get("name", "unknown")),
        environment_api_key=str(environment.get("api_key", "")),
        document=sanitized,
        document_hash=digest,
        fetched_at=datetime.now(UTC).isoformat(),
        flags=flags,
        feature_state_ids=state_ids,
    )
