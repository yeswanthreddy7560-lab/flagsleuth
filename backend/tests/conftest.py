from __future__ import annotations

import os

# Configure an isolated, synthetic test environment before application modules
# import their cached settings. Environment variables take precedence over .env.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["FLAGSLEUTH_DEMO_MODE"] = "true"
os.environ["JWT_SECRET"] = "flagsleuth-test-secret-at-least-32-bytes"
os.environ["FLAGSMITH_API_TOKEN"] = ""
os.environ["FLAGSMITH_SERVER_KEY"] = ""
os.environ["FLAGSMITH_ENVIRONMENT_API_KEY"] = ""
os.environ["SEED_ADMIN_EMAIL"] = "admin@flagsleuth.local"
os.environ["SEED_ADMIN_PASSWORD"] = "flagsleuth-demo"

from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.demo.scenario import DEMO_SCENARIO, build_synthetic_document  # noqa: E402
from app.engine.evaluator import LocalFlagEvaluator  # noqa: E402
from app.engine.runner import ExperimentRunner  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402
from app.security import hash_password  # noqa: E402

ENGINEER_EMAIL = "engineer@flagsleuth.local"
ENGINEER_PASSWORD = "engineer-demo"


def _ensure_user(email: str, password: str, role: str) -> None:
    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.email == email))
        if existing is None:
            db.add(
                User(
                    email=email,
                    password_hash=hash_password(password),
                    role=role,
                )
            )
            db.commit()


@pytest.fixture(scope="session")
def client() -> Iterator[TestClient]:
    settings = get_settings()
    init_db()
    _ensure_user(settings.seed_admin_email, settings.seed_admin_password, "admin")
    _ensure_user(ENGINEER_EMAIL, ENGINEER_PASSWORD, "engineer")

    with TestClient(app) as test_client:
        yield test_client


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    response = client.post(
        "/api/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture(scope="session")
def auth_headers(client: TestClient) -> dict[str, str]:
    settings = get_settings()
    return _login(client, settings.seed_admin_email, settings.seed_admin_password)


@pytest.fixture(scope="session")
def engineer_headers(client: TestClient) -> dict[str, str]:
    return _login(client, ENGINEER_EMAIL, ENGINEER_PASSWORD)


@pytest.fixture
def synthetic_document() -> dict:
    return build_synthetic_document()


@pytest.fixture
def evaluator(synthetic_document: dict) -> LocalFlagEvaluator:
    return LocalFlagEvaluator(synthetic_document)


@pytest.fixture
def runner(evaluator: LocalFlagEvaluator) -> ExperimentRunner:
    return ExperimentRunner(evaluator, DEMO_SCENARIO, budget=128, repeats=2)
