#!/usr/bin/env python
"""Verify a live Flagsmith project and capture an environment snapshot.

This is the M1 acceptance check. It performs reads only.

Usage:
    python scripts/verify_flagsmith.py
    python scripts/verify_flagsmith.py --project flagsleuth-demo --environment staging
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.config import get_settings  # noqa: E402
from app.flagsmith.client import (  # noqa: E402
    FlagsmithError,
    FlagsmithManagementClient,
)
from app.flagsmith.snapshot import build_snapshot  # noqa: E402

EXIT_OK = 0
EXIT_CONFIG = 2
EXIT_SELECTION = 3
EXIT_FLAGSMITH = 4


def _select(
    items: list[dict],
    requested: str | None,
    kind: str,
) -> dict | None:
    if not items:
        return None

    if requested:
        for item in items:
            if str(item.get("name", "")).lower() == requested.lower():
                return item
        for item in items:
            if str(item.get("id", "")) == requested:
                return item
        return None

    return items[0]


def _print_available(items: list[dict], kind: str) -> None:
    names = ", ".join(str(item.get("name", "?")) for item in items) or "(none)"
    print(f"Available {kind}: {names}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify live Flagsmith connectivity.")
    parser.add_argument("--project", help="Project name or numeric id")
    parser.add_argument("--environment", help="Environment name or numeric id")
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "artifacts" / "snapshot.json",
        help="Where to write the full snapshot artifact",
    )
    args = parser.parse_args(argv)

    settings = get_settings()

    print("FlagSleuth - Flagsmith verification")
    print(f"API: {settings.flagsmith_api_url}")

    if not settings.flagsmith_api_token:
        print(
            "\nFLAGSMITH_API_TOKEN is missing.\n"
            "Copy .env.example to .env and add the Organisation Management API token.",
            file=sys.stderr,
        )
        return EXIT_CONFIG

    requested_project = args.project or settings.flagsleuth_project_name
    requested_environment = args.environment or settings.flagsleuth_environment_name

    try:
        with FlagsmithManagementClient(
            api_url=settings.flagsmith_api_url,
            api_token=settings.flagsmith_api_token,
        ) as client:
            projects = client.list_projects()
            project = _select(projects, requested_project, "projects")
            if project is None:
                print(
                    f"\nProject '{requested_project}' was not found.",
                    file=sys.stderr,
                )
                _print_available(projects, "projects")
                return EXIT_SELECTION

            environments = client.list_environments(project_id=project["id"])
            environment = _select(environments, requested_environment, "environments")
            if environment is None:
                print(
                    f"\nEnvironment '{requested_environment}' was not found in "
                    f"project '{project.get('name')}'.",
                    file=sys.stderr,
                )
                _print_available(environments, "environments")
                return EXIT_SELECTION

            environment_api_key = str(environment.get("api_key", ""))
            if not environment_api_key:
                print(
                    "The selected environment has no api_key in the Management API response.",
                    file=sys.stderr,
                )
                return EXIT_SELECTION

            if (
                settings.flagsmith_environment_api_key
                and settings.flagsmith_environment_api_key != environment_api_key
            ):
                print(
                    "\nFLAGSMITH_ENVIRONMENT_API_KEY does not match the resolved "
                    "environment. Refusing to snapshot the wrong environment.",
                    file=sys.stderr,
                )
                return EXIT_SELECTION

            document = client.get_environment_document(environment_api_key)
            feature_states = client.list_feature_states(environment_api_key)

    except FlagsmithError as exc:
        print(f"\nFlagsmith error: {exc}", file=sys.stderr)
        return EXIT_FLAGSMITH

    snapshot = build_snapshot(
        project,
        environment,
        document,
        feature_states=feature_states,
    )

    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(snapshot.to_artifact(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    metadata_path = output.with_name("snapshot.meta.json")
    metadata_path.write_text(
        json.dumps(snapshot.to_metadata(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Project:     {snapshot.project_name} (id={snapshot.project_id})")
    print(f"Environment: {snapshot.environment_name} (id={snapshot.environment_id})")
    print(f"Flags:       {len(snapshot.flags)}")
    print(f"State ids:   {len(snapshot.feature_state_ids)} resolved")

    for flag in snapshot.flags:
        value = "" if flag.value is None else f" value={flag.value!r}"
        print(
            f"  - {flag.name}: enabled={flag.enabled}{value} "
            f"type={flag.feature_type}"
        )

    print(f"Document SHA-256: {snapshot.document_hash}")
    print(f"Artifact:         {output}")
    print(f"Metadata:         {metadata_path}")

    if not settings.flagsmith_server_key:
        print(
            "\nWarning: FLAGSMITH_SERVER_KEY is not set. Snapshots work, but local "
            "SDK evaluation will not until it is configured.",
            file=sys.stderr,
        )

    print("\nOK")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
