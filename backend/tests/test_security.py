from __future__ import annotations

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.db import SessionLocal
from app.flagsmith.snapshot import Snapshot
from app.models import Investigation
from app.rate_limit import login_limiter
from app.services import investigations as investigations_service

BUG_REPORT = (
    "Premium customers in India cannot complete checkout. The payment step "
    "returns payment_amount_mismatch. Standard customers are fine."
)


def _create_investigation(
    client: TestClient, headers: dict[str, str]
) -> dict:
    response = client.post(
        "/api/investigations",
        headers=headers,
        json={"title": "Secret exposure check", "bug_report": BUG_REPORT},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _approve(
    client: TestClient, headers: dict[str, str], investigation_id: str
) -> dict:
    response = client.post(
        f"/api/investigations/{investigation_id}/approval/decision",
        headers=headers,
        json={"decision": "approve", "note": "Reviewed.", "confirm": True},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_responses_never_expose_flagsmith_secrets(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    workspace = client.get("/api/workspace", headers=auth_headers)
    assert workspace.status_code == 200
    assert workspace.headers["cache-control"] == "no-store"
    assert "synthetic-offline" not in workspace.text
    assert "api_key" not in workspace.text
    assert "FLAGSMITH_API_TOKEN" not in workspace.text

    created = _create_investigation(client, auth_headers)
    investigation_id = created["id"]

    for response in (
        client.get(f"/api/investigations/{investigation_id}", headers=auth_headers),
        client.get(
            f"/api/investigations/{investigation_id}/experiments",
            headers=auth_headers,
        ),
    ):
        assert response.status_code == 200
        assert "synthetic-offline" not in response.text
        assert "environment_api_key" not in response.text

    detail = client.get(
        f"/api/investigations/{investigation_id}", headers=auth_headers
    ).json()
    assert "document" not in detail["snapshot"]
    assert "api_key" not in str(detail["snapshot"])


def test_engineer_cannot_decide_or_apply(
    client: TestClient,
    auth_headers: dict[str, str],
    engineer_headers: dict[str, str],
) -> None:
    created = _create_investigation(client, auth_headers)
    investigation_id = created["id"]

    forbidden_decision = client.post(
        f"/api/investigations/{investigation_id}/approval/decision",
        headers=engineer_headers,
        json={"decision": "approve", "note": "", "confirm": True},
    )
    assert forbidden_decision.status_code == 403
    assert "Only an approver" in forbidden_decision.json()["detail"]

    _approve(client, auth_headers, investigation_id)

    forbidden_apply = client.post(
        f"/api/investigations/{investigation_id}/approval/apply",
        headers=engineer_headers,
        json={
            "confirm": True,
            "expected_snapshot_hash": created["snapshot_hash"],
        },
    )
    assert forbidden_apply.status_code == 403
    assert "Only an approver" in forbidden_apply.json()["detail"]


def test_apply_rejects_wrong_hash_and_snapshot_drift(
    client: TestClient,
    auth_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    created = _create_investigation(client, auth_headers)
    investigation_id = created["id"]
    _approve(client, auth_headers, investigation_id)

    settings = get_settings()
    monkeypatch.setattr(settings, "demo_mode", False)

    with SessionLocal() as db:
        investigation = db.get(Investigation, investigation_id)
        assert investigation is not None
        investigation.data_source = "live"
        approval = investigation.approval
        assert approval is not None
        approval.proposal = {**approval.proposal, "featurestate_id": 42}
        db.commit()

    wrong_hash = client.post(
        f"/api/investigations/{investigation_id}/approval/apply",
        headers=auth_headers,
        json={"confirm": True, "expected_snapshot_hash": "0" * 64},
    )
    assert wrong_hash.status_code == 409
    assert "does not match" in wrong_hash.json()["detail"]

    drifted = Snapshot(
        project_id=1,
        project_name=created["project_name"],
        environment_id=2,
        environment_name=created["environment_name"],
        environment_api_key="env-key",
        document={},
        document_hash="f" * 64,
        fetched_at="2026-01-01T00:00:00+00:00",
    )
    monkeypatch.setattr(
        investigations_service.FlagsmithService,
        "capture_live",
        lambda self: drifted,
    )

    stale = client.post(
        f"/api/investigations/{investigation_id}/approval/apply",
        headers=auth_headers,
        json={
            "confirm": True,
            "expected_snapshot_hash": created["snapshot_hash"],
        },
    )
    assert stale.status_code == 409
    assert "changed since this investigation" in stale.json()["detail"]

    detail = client.get(
        f"/api/investigations/{investigation_id}", headers=auth_headers
    ).json()
    assert detail["approval"]["status"] == "approved"
    assert detail["approval"]["applied_at"] is None
    assert detail["approval"]["apply_result"] is None


def test_login_rate_limit(client: TestClient) -> None:
    login_limiter._hits.clear()
    try:
        statuses = [
            client.post(
                "/api/auth/login",
                json={"email": "nobody@example.com", "password": "wrong-password"},
            ).status_code
            for _ in range(11)
        ]
    finally:
        login_limiter._hits.clear()

    assert statuses[:10] == [401] * 10
    assert statuses[10] == 429


def test_token_issuer_and_audience_are_enforced(client: TestClient) -> None:
    settings = get_settings()
    now = datetime.now(UTC)
    common = {
        "sub": "1",
        "role": "admin",
        "iat": now,
        "exp": now + timedelta(minutes=5),
    }

    wrong_issuer = jwt.encode(
        {**common, "iss": "someone-else", "aud": settings.jwt_audience},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    wrong_audience = jwt.encode(
        {**common, "iss": settings.jwt_issuer, "aud": "another-service"},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )

    for token in (wrong_issuer, wrong_audience):
        response = client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 401


def test_oversized_request_body_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        content=b"x" * (get_settings().max_request_bytes + 1),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413


def test_openapi_does_not_expose_server_settings(client: TestClient) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    document = response.text
    assert "flagsmith_api_token" not in document
    assert "jwt_secret" not in document
    assert "seed_admin_password" not in document
