from __future__ import annotations

import pytest

from app.config import get_settings
from app.flagsmith.client import FlagsmithManagementClient


@pytest.mark.live
def test_live_management_api_and_environment_document() -> None:
    settings = get_settings()
    if not settings.flagsmith_api_token:
        pytest.skip("FLAGSMITH_API_TOKEN is not configured")

    with FlagsmithManagementClient(
        settings.flagsmith_api_url,
        settings.flagsmith_api_token,
    ) as client:
        projects = client.list_projects()
        assert isinstance(projects, list)
        if not projects:
            pytest.skip("No Flagsmith projects are visible to this token")

        project = next(
            (
                item
                for item in projects
                if item.get("name") == settings.flagsleuth_project_name
            ),
            projects[0],
        )
        environments = client.list_environments(project_id=project["id"])
        assert isinstance(environments, list)
        if not environments:
            pytest.skip("No environments are visible to this token")

        environment = next(
            (
                item
                for item in environments
                if item.get("name") == settings.flagsleuth_environment_name
            ),
            environments[0],
        )
        document = client.get_environment_document(environment["api_key"])

    assert "feature_states" in document
    assert "project" in document
