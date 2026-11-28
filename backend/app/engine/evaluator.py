from __future__ import annotations

import copy
import json
import os
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from flagsmith import Flagsmith
from flagsmith.offline_handlers import LocalFileHandler

from app.engine.models import Identity


class EvaluationError(RuntimeError):
    """A candidate configuration could not be evaluated."""


@dataclass(frozen=True)
class EvaluatedFlag:
    enabled: bool
    value: Any = None


class LocalFlagEvaluator:
    """Evaluate candidate flag states against a captured environment document.

    The real Flagsmith configuration is fetched once by the adapter. Every
    experiment then mutates a private copy of the environment document and
    evaluates it with the official Flagsmith Python SDK in offline mode. No
    experiment writes to Flagsmith.
    """

    def __init__(
        self,
        environment_document: Mapping[str, Any],
        *,
        server_key: str = "offline",
    ) -> None:
        self._document: dict[str, Any] = copy.deepcopy(dict(environment_document))
        self._server_key = server_key or "offline"
        self._flag_names = [
            str(state["feature"]["name"])
            for state in self._document.get("feature_states", []) or []
        ]

    @property
    def flag_names(self) -> list[str]:
        return list(self._flag_names)

    def baseline_config(self) -> dict[str, bool]:
        return {
            str(state["feature"]["name"]): bool(state.get("enabled"))
            for state in self._document.get("feature_states", []) or []
        }

    def baseline_values(self) -> dict[str, Any]:
        return {
            str(state["feature"]["name"]): state.get("feature_state_value")
            for state in self._document.get("feature_states", []) or []
        }

    def evaluate(
        self,
        config: Mapping[str, bool],
        identity: Identity,
    ) -> dict[str, EvaluatedFlag]:
        unknown = set(config) - set(self._flag_names)
        if unknown:
            raise EvaluationError(
                "Unknown flag(s) in candidate configuration: "
                + ", ".join(sorted(unknown))
            )

        document = self._document_with_config(config)
        path: str | None = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                suffix=".json",
                prefix="flagsleuth-env-",
                delete=False,
                encoding="utf-8",
            ) as handle:
                json.dump(document, handle)
                path = handle.name

            handler = LocalFileHandler(path)
            client = Flagsmith(
                environment_key=self._server_key,
                offline_mode=True,
                offline_handler=handler,
            )
            flags = client.get_identity_flags(
                identifier=identity.identifier,
                traits=identity.to_traits(),
            )
            return {
                flag.feature_name: EvaluatedFlag(
                    enabled=bool(flag.enabled),
                    value=flag.value,
                )
                for flag in flags.all_flags()
            }
        except EvaluationError:
            raise
        except Exception as exc:  # noqa: BLE001 - surfaced as a controlled error
            raise EvaluationError(
                f"Flagsmith local evaluation failed: {type(exc).__name__}"
            ) from exc
        finally:
            if path:
                try:
                    os.unlink(path)
                except OSError:
                    pass

    def _document_with_config(self, config: Mapping[str, bool]) -> dict[str, Any]:
        document = copy.deepcopy(self._document)
        for state in document.get("feature_states", []) or []:
            name = str(state["feature"]["name"])
            if name in config:
                state["enabled"] = bool(config[name])
        return document
