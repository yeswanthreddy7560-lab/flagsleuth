#!/usr/bin/env python
"""Prepare the FlagSleuth demo.

Creates the local admin account and, when live Flagsmith credentials are
configured, creates the six demo flags and aligns their staging states.

Usage:
    python scripts/seed_demo.py
    python scripts/seed_demo.py --skip-flagsmith
    python scripts/seed_demo.py --reset-password

This script performs writes to Flagsmith only when explicitly run. It is not
part of an investigation and it never bypasses the approval flow.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from sqlalchemy import select  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.flagsmith.client import FlagsmithError  # noqa: E402
from app.models import User  # noqa: E402
from app.security import hash_password  # noqa: E402
from app.services.flagsmith_service import (  # noqa: E402
    FlagsmithNotConfigured,
    FlagsmithService,
    FlagsmithTargetError,
)

EXIT_OK = 0
EXIT_CONFIG = 2
EXIT_FLAGSMITH = 4


def seed_admin(reset_password: bool) -> str:
    settings = get_settings()
    init_db()

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == settings.seed_admin_email))
        if user is None:
            user = User(
                email=settings.seed_admin_email,
                password_hash=hash_password(settings.seed_admin_password),
                role="admin",
            )
            db.add(user)
            db.commit()
            return "created"

        if reset_password:
            user.password_hash = hash_password(settings.seed_admin_password)
            db.commit()
            return "password reset"

    return "already exists"


def seed_flags() -> dict:
    settings = get_settings()
    service = FlagsmithService(settings)
    return service.seed_demo_flags()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Seed the FlagSleuth demo.")
    parser.add_argument(
        "--skip-flagsmith",
        action="store_true",
        help="Only create the local admin account.",
    )
    parser.add_argument(
        "--reset-password",
        action="store_true",
        help="Reset the local admin password to SEED_ADMIN_PASSWORD.",
    )
    args = parser.parse_args(argv)

    settings = get_settings()

    print("FlagSleuth - demo seed")
    print(f"Database: {settings.database_url}")
    print(f"Admin:    {settings.seed_admin_email}")
    print()

    admin_status = seed_admin(reset_password=args.reset_password)
    print(f"Local admin account: {admin_status}")

    if args.skip_flagsmith:
        print("Flagsmith seeding skipped by request.")
        return EXIT_OK

    if settings.demo_mode:
        print(
            "FLAGSLEUTH_DEMO_MODE is true, so no Flagsmith write was attempted. "
            "Disable demo mode to seed live flags."
        )
        return EXIT_OK

    if not settings.flagsmith_api_token:
        print(
            "\nFLAGSMITH_API_TOKEN is missing. The local account is ready, but the "
            "demo flags were not created.\nCopy .env.example to .env, add the token, "
            "and run this script again.",
            file=sys.stderr,
        )
        return EXIT_CONFIG

    try:
        summary = seed_flags()
    except (FlagsmithNotConfigured, FlagsmithTargetError, FlagsmithError) as exc:
        print(f"\nFlagsmith seeding failed: {exc}", file=sys.stderr)
        return EXIT_FLAGSMITH

    print(
        f"\nFlagsmith project/environment: {summary['project']}/{summary['environment']}"
    )
    print(f"Created: {', '.join(summary['created']) or '(none)'}")
    print(f"Updated states: {', '.join(summary['updated']) or '(none)'}")
    for flag in summary["flags"]:
        print(
            f"  - {flag['name']}: enabled={flag['enabled']} risk={flag['risk']}"
        )

    if not settings.flagsmith_server_key:
        print(
            "\nWarning: FLAGSMITH_SERVER_KEY is not set. The Management API can "
            "read and write, but local SDK evaluation needs the server key.",
            file=sys.stderr,
        )

    print("\nOK")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
