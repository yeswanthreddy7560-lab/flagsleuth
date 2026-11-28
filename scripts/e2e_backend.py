"""Run a demo-mode backend for Playwright E2E tests.

This script is intentionally isolated from the normal development database and
from any live Flagsmith configuration. It always uses synthetic data and a
throwaway SQLite file. Never use it for a live demo.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))

os.environ.setdefault("FLAGSLEUTH_DEMO_MODE", "true")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{(REPO_ROOT / 'e2e.db').as_posix()}")
os.environ.setdefault("JWT_SECRET", "e2e-only-secret-at-least-32-characters-long")
os.environ.setdefault("FLAGSMITH_API_TOKEN", "")
os.environ.setdefault("FLAGSMITH_SERVER_KEY", "")
os.environ.setdefault("FLAGSMITH_ENVIRONMENT_API_KEY", "")
os.environ.setdefault("SEED_ADMIN_EMAIL", "admin@flagsleuth.local")
os.environ.setdefault("SEED_ADMIN_PASSWORD", "flagsleuth-demo")

import uvicorn  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.models import User  # noqa: E402
from app.security import hash_password  # noqa: E402


def main() -> None:
    settings = get_settings()
    init_db()

    with SessionLocal() as db:
        admin = db.scalar(
            select(User).where(User.email == settings.seed_admin_email)
        )
        if admin is None:
            db.add(
                User(
                    email=settings.seed_admin_email,
                    password_hash=hash_password(settings.seed_admin_password),
                    role="admin",
                )
            )
        engineer = db.scalar(
            select(User).where(User.email == "engineer@flagsleuth.local")
        )
        if engineer is None:
            db.add(
                User(
                    email="engineer@flagsleuth.local",
                    password_hash=hash_password("engineer-demo"),
                    role="engineer",
                )
            )
        db.commit()

    print("FlagSleuth E2E backend: synthetic demo mode on 127.0.0.1:8000")
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        log_level="warning",
    )


if __name__ == "__main__":
    main()
