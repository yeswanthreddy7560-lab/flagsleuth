from __future__ import annotations

import copy
import socket
import threading
import time
from collections.abc import Iterator
from typing import Any

import pytest
import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.db import Base
from app.demo.scenario import DEMO_FLAGS
from app.models import User
from app.schemas import InvestigationCreate
from app.services.investigations import (
    ApprovalConflict,
    apply_approval,
    create_investigation,
    decide_approval,
)

TOKEN = "mock-management-token"
ENVIRONMENT_KEY = "mock-environment-key"


class MockFlagsmith:
    """In-process imitation of the Management API endpoints FlagSleuth uses."""

    def __init__(self) -> None:
        self.ignore_writes = False
        self.patch_calls: list[dict[str, Any]] = []
        self.project = {"id": 1, "name": "flagsleuth-demo"}
        self.environment = {
            "id": 1,
            "name": "staging",
            "api_key": ENVIRONMENT_KEY,
            "project": 1,
        }
        self.states: list[dict[str, Any]] = []
        self.reset()

    def reset(self) -> None:
        self.states = []
        for index, flag in enumerate(DEMO_FLAGS, start=1):
            self.states.append(
                {
                    "id": 100 + index,
                    "feature": {
                        "id": index,
                        "name": flag.name,
                        "type": "STANDARD",
                    },
                    "enabled": flag.default_enabled,
                    "feature_state_value": None,
                    "featurestate_uuid": f"00000000-0000-0000-0000-{index:012d}",
                    "feature_segment": None,
                    "multivariate_feature_state_values": [],
                }
            )

    def state(self, name: str) -> dict[str, Any]:
        return next(
            state
            for state in self.states
            if state["feature"]["name"] == name
        )

    def document(self) -> dict[str, Any]:
        return {
            "api_key": ENVIRONMENT_KEY,
            "name": "staging",
            "project": {"segments": []},
            "feature_states": copy.deepcopy(self.states),
            "identity_overrides": [],
        }

    def app(self) -> FastAPI:
        api = FastAPI()

        def require_token(authorization: str | None = Header(default=None)) -> None:
            if authorization != f"Api-Key {TOKEN}":
                raise HTTPException(status_code=401, detail="bad token")

        def page(items: list[dict[str, Any]]) -> dict[str, Any]:
            return {"results": items, "next": None}

        @api.get("/api/v1/projects/", dependencies=[Depends(require_token)])
        def list_projects() -> dict[str, Any]:
            return page([self.project])

        @api.get("/api/v1/environments/", dependencies=[Depends(require_token)])
        def list_environments(project: int | None = None) -> dict[str, Any]:
            if project is not None and project != self.project["id"]:
                return page([])
            return page([self.environment])

        @api.get(
            "/api/v1/environments/{environment_key}/document/",
            dependencies=[Depends(require_token)],
        )
        def environment_document(environment_key: str) -> dict[str, Any]:
            if environment_key != ENVIRONMENT_KEY:
                raise HTTPException(status_code=404)
            return self.document()

        @api.get(
            "/api/v1/environments/{environment_key}/featurestates/",
            dependencies=[Depends(require_token)],
        )
        def feature_states(environment_key: str) -> dict[str, Any]:
            if environment_key != ENVIRONMENT_KEY:
                raise HTTPException(status_code=404)
            return page(copy.deepcopy(self.states))

        @api.get(
            "/api/v1/projects/{project_id}/features/",
            dependencies=[Depends(require_token)],
        )
        def project_features(project_id: int) -> dict[str, Any]:
            if project_id != self.project["id"]:
                raise HTTPException(status_code=404)
            return page([state["feature"] for state in self.states])

        @api.post(
            "/api/v1/projects/{project_id}/features/",
            dependencies=[Depends(require_token)],
        )
        def create_feature(project_id: int, payload: dict[str, Any]) -> dict[str, Any]:
            if project_id != self.project["id"]:
                raise HTTPException(status_code=404)
            index = len(self.states) + 1
            feature = {
                "id": index,
                "name": payload["name"],
                "type": payload.get("type", "STANDARD"),
            }
            self.states.append(
                {
                    "id": 100 + index,
                    "feature": feature,
                    "enabled": bool(payload.get("default_enabled", False)),
                    "feature_state_value": payload.get("initial_value"),
                    "featurestate_uuid": f"00000000-0000-0000-0001-{index:012d}",
                    "feature_segment": None,
                    "multivariate_feature_state_values": [],
                }
            )
            return feature

        @api.patch(
            "/api/v1/environments/{environment_key}/featurestates/{state_id}/",
            dependencies=[Depends(require_token)],
        )
        def update_feature_state(
            environment_key: str,
            state_id: int,
            payload: dict[str, Any],
        ) -> dict[str, Any]:
            if environment_key != ENVIRONMENT_KEY:
                raise HTTPException(status_code=404)
            state = next(
                (item for item in self.states if item["id"] == state_id),
                None,
            )
            if state is None:
                raise HTTPException(status_code=404)
            self.patch_calls.append(
                {"id": state_id, "payload": copy.deepcopy(payload)}
            )
            if not self.ignore_writes:
                if "enabled" in payload:
                    state["enabled"] = bool(payload["enabled"])
                if "feature_state_value" in payload:
                    state["feature_state_value"] = payload["feature_state_value"]
            return copy.deepcopy(state)

        return api


@pytest.fixture
def mock_flagsmith() -> Iterator[tuple[MockFlagsmith, str]]:
    mock = MockFlagsmith()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]

    server = uvicorn.Server(
        uvicorn.Config(
            mock.app(),
            host="127.0.0.1",
            port=port,
            log_level="error",
        )
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    deadline = time.monotonic() + 10
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.02)
    if not server.started:
        raise RuntimeError("Mock Flagsmith server did not start")

    try:
        yield mock, f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(timeout=5)


@pytest.fixture
def live_settings(mock_flagsmith: tuple[MockFlagsmith, str]) -> Settings:
    _, url = mock_flagsmith
    return Settings(
        _env_file=None,
        demo_mode=False,
        flagsmith_api_url=url,
        flagsmith_api_token=TOKEN,
        flagsmith_server_key="mock-server-key",
        flagsmith_environment_api_key="",
        flagsleuth_project_name="flagsleuth-demo",
        flagsleuth_environment_name="staging",
        experiment_budget=64,
        experiment_repeats=2,
        retest_attempts=2,
    )


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        yield session
    engine.dispose()


@pytest.fixture
def user(db: Session) -> User:
    account = User(
        email="live-path@flagsleuth.local",
        password_hash="not-used-in-this-test",
        role="admin",
    )
    db.add(account)
    db.commit()
    return account


def _create(db: Session, user: User, settings: Settings):
    return create_investigation(
        db,
        user=user,
        payload=InvestigationCreate(
            title="Mock live checkout failure",
            bug_report=(
                "Premium customer in India sees payment_amount_mismatch at checkout."
            ),
        ),
        settings=settings,
    )


def test_live_management_path_apply_and_drift(
    mock_flagsmith: tuple[MockFlagsmith, str],
    live_settings: Settings,
    db: Session,
    user: User,
) -> None:
    mock, _ = mock_flagsmith

    investigation = _create(db, user, live_settings)
    assert investigation.status == "completed"
    assert investigation.data_source == "live"
    assert investigation.result is not None
    assert investigation.result["minimal_set"] == [
        "new_checkout",
        "tax_engine_v2",
    ]
    assert investigation.approval is not None
    assert investigation.approval.status == "pending"

    proposal = investigation.approval.proposal
    assert proposal["flag"] == "tax_engine_v2"
    assert isinstance(proposal["featurestate_id"], int)

    investigation = decide_approval(
        db,
        user=user,
        investigation=investigation,
        decision="approve",
        note="Mock live path approval",
        confirm=True,
    )
    investigation = apply_approval(
        db,
        user=user,
        investigation=investigation,
        confirm=True,
        expected_snapshot_hash=investigation.snapshot.document_hash,
        settings=live_settings,
    )

    assert investigation.approval is not None
    assert investigation.approval.status == "applied"
    assert investigation.approval.apply_result["verified_fix"] is True
    assert investigation.approval.apply_result["rollback"]["performed"] is False
    assert mock.state("tax_engine_v2")["enabled"] is False
    assert mock.patch_calls[-1]["payload"] == {"enabled": False}

    mock.reset()
    investigation = _create(db, user, live_settings)
    assert investigation.approval is not None
    investigation = decide_approval(
        db,
        user=user,
        investigation=investigation,
        decision="approve",
        note="Drift check",
        confirm=True,
    )

    mock.state("express_shipping")["enabled"] = False

    with pytest.raises(ApprovalConflict, match="changed since"):
        apply_approval(
            db,
            user=user,
            investigation=investigation,
            confirm=True,
            expected_snapshot_hash=investigation.snapshot.document_hash,
            settings=live_settings,
        )

    assert mock.state("tax_engine_v2")["enabled"] is True


def test_live_management_path_rolls_back_when_write_does_not_verify(
    mock_flagsmith: tuple[MockFlagsmith, str],
    live_settings: Settings,
    db: Session,
    user: User,
) -> None:
    mock, _ = mock_flagsmith
    mock.ignore_writes = True

    investigation = _create(db, user, live_settings)
    assert investigation.approval is not None
    investigation = decide_approval(
        db,
        user=user,
        investigation=investigation,
        decision="approve",
        note="Rollback check",
        confirm=True,
    )
    investigation = apply_approval(
        db,
        user=user,
        investigation=investigation,
        confirm=True,
        expected_snapshot_hash=investigation.snapshot.document_hash,
        settings=live_settings,
    )

    assert investigation.approval is not None
    assert investigation.approval.status == "rolled_back"
    assert investigation.approval.apply_result["verified_fix"] is False
    assert investigation.approval.apply_result["rollback"]["performed"] is True
    assert [call["payload"] for call in mock.patch_calls] == [
        {"enabled": False},
        {"enabled": True},
    ]
