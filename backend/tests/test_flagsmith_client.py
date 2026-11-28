from __future__ import annotations

import json

import httpx
import pytest
import respx

from app.flagsmith.client import (
    FlagsmithAuthError,
    FlagsmithManagementClient,
    FlagsmithNotFoundError,
    FlagsmithRateLimitError,
    FlagsmithUnavailableError,
)

BASE = "https://flagsmith.test"


def make_client(**kwargs) -> FlagsmithManagementClient:
    return FlagsmithManagementClient(BASE, "test-token", **kwargs)


@respx.mock
def test_list_projects_reads_paginated_results() -> None:
    route = respx.get(url__startswith=f"{BASE}/api/v1/projects/").mock(
        return_value=httpx.Response(
            200,
            json={
                "count": 1,
                "next": None,
                "previous": None,
                "results": [{"id": 1, "name": "demo"}],
            },
        )
    )

    with make_client() as client:
        projects = client.list_projects()

    assert projects == [{"id": 1, "name": "demo"}]
    assert route.called
    assert route.calls[0].request.headers["Authorization"] == "Api-Key test-token"


@respx.mock
def test_environment_document_uses_the_verified_path() -> None:
    route = respx.get(f"{BASE}/api/v1/environments/env-key/document/").mock(
        return_value=httpx.Response(
            200,
            json={"api_key": "env-key", "feature_states": []},
        )
    )

    with make_client() as client:
        document = client.get_environment_document("env-key")

    assert document["api_key"] == "env-key"
    assert route.called


@respx.mock
def test_auth_error_is_specific() -> None:
    respx.get(url__startswith=f"{BASE}/api/v1/projects/").mock(
        return_value=httpx.Response(401)
    )

    with pytest.raises(FlagsmithAuthError):
        with make_client() as client:
            client.list_projects()


@respx.mock
def test_not_found_is_specific() -> None:
    respx.get(f"{BASE}/api/v1/environments/missing/document/").mock(
        return_value=httpx.Response(404)
    )

    with pytest.raises(FlagsmithNotFoundError):
        with make_client() as client:
            client.get_environment_document("missing")


@respx.mock
def test_rate_limit_retries_once() -> None:
    route = respx.get(url__startswith=f"{BASE}/api/v1/projects/").mock(
        side_effect=[
            httpx.Response(429, headers={"Retry-After": "0"}),
            httpx.Response(
                200,
                json={"count": 0, "next": None, "previous": None, "results": []},
            ),
        ]
    )

    with make_client(max_retries=1) as client:
        projects = client.list_projects()

    assert projects == []
    assert route.call_count == 2


@respx.mock
def test_rate_limit_exhaustion_raises() -> None:
    respx.get(url__startswith=f"{BASE}/api/v1/projects/").mock(
        return_value=httpx.Response(429, headers={"Retry-After": "0"})
    )

    with pytest.raises(FlagsmithRateLimitError):
        with make_client(max_retries=0) as client:
            client.list_projects()


@respx.mock
def test_server_error_becomes_unavailable() -> None:
    respx.get(url__startswith=f"{BASE}/api/v1/projects/").mock(
        return_value=httpx.Response(503)
    )

    with pytest.raises(FlagsmithUnavailableError):
        with make_client(max_retries=0) as client:
            client.list_projects()


@respx.mock
def test_update_feature_state_patches_only_supplied_fields() -> None:
    route = respx.patch(
        f"{BASE}/api/v1/environments/env-key/featurestates/42/"
    ).mock(return_value=httpx.Response(200, json={"id": 42, "enabled": False}))

    with make_client() as client:
        result = client.update_feature_state("env-key", 42, {"enabled": False})

    assert result["enabled"] is False
    assert json.loads(route.calls[0].request.content) == {"enabled": False}


@respx.mock
def test_create_feature_posts_the_verified_payload() -> None:
    route = respx.post(f"{BASE}/api/v1/projects/7/features/").mock(
        return_value=httpx.Response(
            201, json={"id": 9, "name": "tax_engine_v2"}
        )
    )

    with make_client() as client:
        result = client.create_feature(
            7,
            name="tax_engine_v2",
            default_enabled=True,
            description="Calculates tax with the new engine.",
        )

    assert result["id"] == 9
    assert json.loads(route.calls[0].request.content) == {
        "name": "tax_engine_v2",
        "type": "STANDARD",
        "default_enabled": True,
        "description": "Calculates tax with the new engine.",
    }
