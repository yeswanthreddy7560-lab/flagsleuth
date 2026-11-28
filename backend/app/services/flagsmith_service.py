from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from app.config import Settings
from app.demo.scenario import DEMO_FLAG_INDEX, DEMO_FLAGS, build_synthetic_document
from app.flagsmith.client import (
    FlagsmithError,
    FlagsmithManagementClient,
)
from app.flagsmith.snapshot import Snapshot, build_snapshot


class FlagsmithNotConfigured(RuntimeError):
    """No Management API token is available."""


class FlagsmithTargetError(RuntimeError):
    """The configured project or environment could not be resolved safely."""


class FlagsmithWriteRefused(RuntimeError):
    """A write was refused because it would be unsafe or synthetic."""


@dataclass
class Capture:
    snapshot: Snapshot
    data_source: Literal["live", "synthetic"]


class FlagsmithService:
    """Server-side Flagsmith adapter used by the API and the seed script.

    Every method opens a short-lived Management API client. Keys never leave
    this process and are never included in responses or logs.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    # ------------------------------------------------------------------
    # Client / target resolution
    # ------------------------------------------------------------------

    def _client(self) -> FlagsmithManagementClient:
        if not self.settings.flagsmith_api_token:
            raise FlagsmithNotConfigured(
                "FLAGSMITH_API_TOKEN is not configured on the server."
            )
        return FlagsmithManagementClient(
            api_url=self.settings.flagsmith_api_url,
            api_token=self.settings.flagsmith_api_token,
        )

    @staticmethod
    def _match(
        items: list[dict[str, Any]],
        requested: str,
        *,
        include_api_key: bool = False,
    ) -> dict[str, Any] | None:
        wanted = requested.strip().lower()
        if not wanted:
            return None

        for item in items:
            if str(item.get("name", "")).lower() == wanted:
                return item
        for item in items:
            if str(item.get("id", "")) == requested.strip():
                return item
        if include_api_key:
            for item in items:
                if str(item.get("api_key", "")).lower() == wanted:
                    return item
        return None

    def _resolve_target(
        self, client: FlagsmithManagementClient
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        projects = client.list_projects()
        project = self._match(projects, self.settings.flagsleuth_project_name)
        if project is None:
            available = ", ".join(str(p.get("name", "?")) for p in projects) or "(none)"
            raise FlagsmithTargetError(
                f"Project '{self.settings.flagsleuth_project_name}' was not found. "
                f"Available projects: {available}. Set FLAGSLEUTH_PROJECT_NAME in .env."
            )

        environments = client.list_environments(project_id=project["id"])
        environment = self._match(
            environments,
            self.settings.flagsleuth_environment_name,
            include_api_key=True,
        )
        if environment is None:
            available = (
                ", ".join(str(e.get("name", "?")) for e in environments) or "(none)"
            )
            raise FlagsmithTargetError(
                f"Environment '{self.settings.flagsleuth_environment_name}' was not "
                f"found in project '{project.get('name')}'. Available environments: "
                f"{available}. Set FLAGSLEUTH_ENVIRONMENT_NAME in .env."
            )

        configured_key = self.settings.flagsmith_environment_api_key.strip()
        if configured_key and configured_key != str(environment.get("api_key", "")):
            raise FlagsmithTargetError(
                "FLAGSMITH_ENVIRONMENT_API_KEY does not match the resolved "
                "environment. Refusing to use the wrong environment."
            )

        return project, environment

    # ------------------------------------------------------------------
    # Snapshots
    # ------------------------------------------------------------------

    def capture_live(self) -> Snapshot:
        with self._client() as client:
            project, environment = self._resolve_target(client)
            environment_key = str(environment.get("api_key", ""))
            if not environment_key:
                raise FlagsmithTargetError(
                    "The resolved environment has no api_key in the Management API."
                )
            document = client.get_environment_document(environment_key)
            feature_states = client.list_feature_states(environment_key)

        return build_snapshot(
            project,
            environment,
            document,
            feature_states=feature_states,
        )

    def capture_synthetic(self) -> Snapshot:
        document = build_synthetic_document()
        return build_snapshot(
            project={"id": None, "name": self.settings.flagsleuth_project_name},
            environment={
                "id": None,
                "name": self.settings.flagsleuth_environment_name,
                "api_key": "synthetic-offline",
            },
            document=document,
            feature_states=[],
        )

    def capture(self) -> Capture:
        if self.settings.demo_mode:
            return Capture(snapshot=self.capture_synthetic(), data_source="synthetic")
        return Capture(snapshot=self.capture_live(), data_source="live")

    def workspace(self) -> Capture | None:
        """Return the current configuration, or None when it is unavailable."""
        if self.settings.demo_mode:
            return Capture(snapshot=self.capture_synthetic(), data_source="synthetic")
        if not self.settings.flagsmith_api_token:
            return None
        return Capture(snapshot=self.capture_live(), data_source="live")

    # ------------------------------------------------------------------
    # Writes (only after explicit human approval)
    # ------------------------------------------------------------------

    def update_feature_state(
        self,
        environment_api_key: str,
        featurestate_id: int,
        *,
        enabled: bool,
    ) -> dict[str, Any]:
        if self.settings.demo_mode:
            raise FlagsmithWriteRefused(
                "Synthetic demo mode never writes to Flagsmith. "
                "Set FLAGSLEUTH_DEMO_MODE=false and configure live credentials."
            )
        if not environment_api_key or environment_api_key == "synthetic-offline":
            raise FlagsmithWriteRefused(
                "This snapshot is not attached to a live Flagsmith environment."
            )
        with self._client() as client:
            return client.update_feature_state(
                environment_api_key,
                featurestate_id,
                {"enabled": bool(enabled)},
            )

    # ------------------------------------------------------------------
    # Seed helpers
    # ------------------------------------------------------------------

    def seed_demo_flags(self) -> dict[str, Any]:
        """Create the six demo flags if missing and align their states.

        This is an explicit setup operation run by scripts/seed_demo.py, not
        part of an investigation. It returns a summary of what changed.
        """
        if self.settings.demo_mode:
            raise FlagsmithWriteRefused(
                "Synthetic demo mode cannot seed Flagsmith. Disable demo mode first."
            )

        created: list[str] = []
        updated: list[str] = []

        with self._client() as client:
            project, environment = self._resolve_target(client)
            environment_key = str(environment["api_key"])
            existing = client.list_project_features(project["id"])
            existing_names = {str(feature.get("name")) for feature in existing}

            for flag in DEMO_FLAGS:
                if flag.name not in existing_names:
                    try:
                        client.create_feature(
                            project["id"],
                            name=flag.name,
                            default_enabled=flag.default_enabled,
                            description=flag.description,
                        )
                        created.append(flag.name)
                    except FlagsmithError as exc:
                        raise FlagsmithError(
                            f"Could not create feature '{flag.name}': {exc}"
                        ) from exc

            states = client.list_feature_states(environment_key)
            state_by_name: dict[str, dict[str, Any]] = {}
            for state in states:
                if state.get("feature_segment") is not None:
                    continue
                feature = state.get("feature") or {}
                name = feature.get("name")
                if isinstance(name, str):
                    state_by_name[name] = state

            for flag in DEMO_FLAGS:
                state = state_by_name.get(flag.name)
                if state is None:
                    continue
                if bool(state.get("enabled")) != flag.default_enabled:
                    client.update_feature_state(
                        environment_key,
                        int(state["id"]),
                        {"enabled": flag.default_enabled},
                    )
                    updated.append(flag.name)

        return {
            "project": project.get("name"),
            "environment": environment.get("name"),
            "created": created,
            "updated": updated,
            "flags": [
                {
                    "name": flag.name,
                    "enabled": flag.default_enabled,
                    "risk": flag.risk,
                    "description": flag.description,
                }
                for flag in DEMO_FLAGS
            ],
        }


def demo_flag_metadata(name: str) -> dict[str, str]:
    flag = DEMO_FLAG_INDEX.get(name)
    if flag is None:
        return {"description": "", "risk": "medium", "risk_rationale": ""}
    return {
        "description": flag.description,
        "risk": flag.risk,
        "risk_rationale": flag.risk_rationale,
    }
