from __future__ import annotations

from app.demo.scenario import build_synthetic_document
from app.flagsmith.snapshot import (
    REDACTED,
    build_snapshot,
    document_hash,
    extract_flags,
    sanitize_environment_document,
)


def test_hash_is_independent_of_key_order() -> None:
    assert document_hash({"a": 1, "b": 2}) == document_hash({"b": 2, "a": 1})


def test_hash_changes_when_a_flag_changes() -> None:
    first = build_synthetic_document()
    second = build_synthetic_document({"new_checkout": False})

    assert document_hash(first) != document_hash(second)


def test_sanitize_redacts_the_environment_api_key() -> None:
    document = {"api_key": "real-environment-key", "feature_states": []}

    sanitized = sanitize_environment_document(document)

    assert sanitized["api_key"] == REDACTED
    assert document["api_key"] == "real-environment-key"


def test_extract_flags_is_sorted_and_complete() -> None:
    flags = extract_flags(build_synthetic_document())
    names = [flag.name for flag in flags]

    assert len(flags) == 6
    assert names == sorted(names)
    assert "new_checkout" in names


def test_build_snapshot_produces_metadata_without_the_document() -> None:
    document = build_synthetic_document()
    snapshot = build_snapshot(
        project={"id": 1, "name": "flagsleuth-demo"},
        environment={"id": 2, "name": "staging", "api_key": "env-key"},
        document=document,
    )
    metadata = snapshot.to_metadata()

    assert metadata["project"]["name"] == "flagsleuth-demo"
    assert metadata["environment"]["name"] == "staging"
    assert metadata["flag_count"] == 6
    assert "document" not in metadata
    assert "env-key" not in str(metadata)


def test_feature_state_ids_target_default_states_only() -> None:
    document = build_synthetic_document()
    snapshot = build_snapshot(
        project={"id": 1, "name": "flagsleuth-demo"},
        environment={"id": 2, "name": "staging", "api_key": "env-key"},
        document=document,
        feature_states=[
            {
                "id": 10,
                "feature": {"name": "new_checkout"},
                "feature_segment": None,
            },
            {
                "id": 11,
                "feature": {"name": "tax_engine_v2"},
                "feature_segment": {"id": 3},
            },
            {
                "id": 12,
                "feature": {"name": "premium_features"},
                "identity": {"id": 4},
            },
            {
                "id": 13,
                "feature": {"name": "payment_retries"},
                "feature_segment": None,
            },
        ],
    )

    assert snapshot.feature_state_ids == {
        "new_checkout": 10,
        "payment_retries": 13,
    }
    assert snapshot.to_artifact()["feature_state_ids"]["new_checkout"] == 10
