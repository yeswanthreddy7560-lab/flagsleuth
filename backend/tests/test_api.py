from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_reports_demo_mode(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["demo_mode"] is True
    assert body["flagsmith_configured"] is False


def test_login_rejects_bad_credentials(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        json={"email": "admin@flagsleuth.local", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert "Invalid email or password" in response.json()["detail"]


def test_protected_routes_require_auth(client: TestClient) -> None:
    assert client.get("/api/workspace").status_code == 401
    assert client.get("/api/investigations").status_code == 401
    assert (
        client.post(
            "/api/investigations",
            json={"title": "Test", "bug_report": "Checkout fails for premium users."},
        ).status_code
        == 401
    )


def test_workspace_is_labelled_synthetic(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.get("/api/workspace", headers=auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["connected"] is False
    assert body["data_source"] == "synthetic"
    assert body["demo_mode"] is True
    assert len(body["flags"]) == 6
    assert "Synthetic demo data" in body["message"]


def test_investigation_end_to_end(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.post(
        "/api/investigations",
        headers=auth_headers,
        json={
            "title": "Premium checkout fails in India",
            "bug_report": (
                "Premium customers in India cannot complete checkout. The payment "
                "step reports a payment_amount_mismatch. This started after the "
                "new checkout and tax engine rollout."
            ),
        },
    )

    assert response.status_code == 201, response.text
    body = response.json()
    investigation_id = body["id"]

    assert body["status"] == "completed"
    assert body["data_source"] == "synthetic"
    assert body["result"]["minimal_set"] == ["new_checkout", "tax_engine_v2"]
    assert body["result"]["global_minimum"] is True
    assert body["result"]["exhaustive"] is True
    assert body["result"]["limitations"] == []
    assert body["report"]["confidence"] == "high"
    assert body["approval"]["status"] == "pending"
    assert body["approval"]["proposal"]["flag"] == "tax_engine_v2"
    assert body["approval"]["proposal"]["risk"] == "low"
    assert body["approval"]["proposal"]["featurestate_id"] is None
    assert len(body["experiments"]) >= 15
    assert body["agent_plan"]["outcome"]["global_minimum"] is True
    assert body["snapshot"]["flag_count"] == 6

    detail = client.get(
        f"/api/investigations/{investigation_id}", headers=auth_headers
    )
    assert detail.status_code == 200
    assert detail.json()["id"] == investigation_id

    listing = client.get("/api/investigations", headers=auth_headers)
    assert listing.status_code == 200
    assert any(item["id"] == investigation_id for item in listing.json())

    experiments = client.get(
        f"/api/investigations/{investigation_id}/experiments",
        headers=auth_headers,
    )
    assert experiments.status_code == 200
    assert len(experiments.json()) >= 15
    assert {row["status"] for row in experiments.json()} == {"fail", "pass"}


def test_approval_requires_explicit_confirmation(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    created = client.post(
        "/api/investigations",
        headers=auth_headers,
        json={
            "title": "Approval gate test",
            "bug_report": "Premium India checkout fails with a payment mismatch.",
        },
    )
    assert created.status_code == 201
    investigation_id = created.json()["id"]

    unconfirmed = client.post(
        f"/api/investigations/{investigation_id}/approval/decision",
        headers=auth_headers,
        json={"decision": "approve", "note": "", "confirm": False},
    )
    assert unconfirmed.status_code == 400
    assert "explicit confirmation" in unconfirmed.json()["detail"]

    approved = client.post(
        f"/api/investigations/{investigation_id}/approval/decision",
        headers=auth_headers,
        json={"decision": "approve", "note": "Reviewed the evidence.", "confirm": True},
    )
    assert approved.status_code == 200
    assert approved.json()["approval"]["status"] == "approved"

    applied = client.post(
        f"/api/investigations/{investigation_id}/approval/apply",
        headers=auth_headers,
        json={
            "confirm": True,
            "expected_snapshot_hash": created.json()["snapshot_hash"],
        },
    )
    assert applied.status_code == 409
    assert "Synthetic demo data cannot be written" in applied.json()["detail"]


def test_rejection_is_recorded(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    created = client.post(
        "/api/investigations",
        headers=auth_headers,
        json={
            "title": "Rejection test",
            "bug_report": "Premium India checkout fails with a payment mismatch.",
        },
    )
    investigation_id = created.json()["id"]

    rejected = client.post(
        f"/api/investigations/{investigation_id}/approval/decision",
        headers=auth_headers,
        json={"decision": "reject", "note": "Not this release."},
    )
    assert rejected.status_code == 200
    assert rejected.json()["approval"]["status"] == "rejected"
    assert rejected.json()["approval"]["decision_note"] == "Not this release."
