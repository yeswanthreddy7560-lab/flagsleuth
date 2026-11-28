from __future__ import annotations

import logging
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 20.0
MAX_RETRIES = 2


class FlagsmithError(RuntimeError):
    """Base class for Flagsmith integration failures."""


class FlagsmithAuthError(FlagsmithError):
    """The Management API token is missing, invalid, or lacks permission."""


class FlagsmithNotFoundError(FlagsmithError):
    """The requested project, environment, or feature does not exist."""


class FlagsmithRateLimitError(FlagsmithError):
    """Flagsmith asked us to slow down."""

    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class FlagsmithUnavailableError(FlagsmithError):
    """Flagsmith could not be reached or returned a server error."""


class FlagsmithManagementClient:
    """Thin, typed wrapper around the Flagsmith Management API.

    Only endpoints that have been verified against the published OpenAPI
    specification are implemented. The client never logs the API token or
    request headers.
    """

    def __init__(
        self,
        api_url: str,
        api_token: str,
        *,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        max_retries: int = MAX_RETRIES,
    ) -> None:
        if not api_url:
            raise ValueError("Flagsmith API URL is required")
        if not api_token:
            raise ValueError("Flagsmith Management API token is required")

        self.api_url = api_url.rstrip("/")
        self._max_retries = max(0, max_retries)
        self._client = httpx.Client(
            base_url=self.api_url,
            headers={
                "Authorization": f"Api-Key {api_token}",
                "Accept": "application/json",
            },
            timeout=httpx.Timeout(timeout),
            follow_redirects=True,
        )

    def __enter__(self) -> FlagsmithManagementClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    # ------------------------------------------------------------------
    # Transport
    # ------------------------------------------------------------------

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        last_error: Exception | None = None

        for attempt in range(self._max_retries + 1):
            try:
                response = self._client.request(method, path, **kwargs)
            except httpx.HTTPError as exc:
                last_error = exc
                if attempt < self._max_retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise FlagsmithUnavailableError(
                    f"Could not reach Flagsmith at {self.api_url}."
                ) from exc

            if response.status_code in (401, 403):
                raise FlagsmithAuthError(
                    "Flagsmith rejected the Management API token "
                    f"(HTTP {response.status_code}). Check FLAGSMITH_API_TOKEN."
                )
            if response.status_code == 404:
                raise FlagsmithNotFoundError(
                    f"Flagsmith returned 404 for {method} {path}."
                )
            if response.status_code == 429:
                retry_after_header = response.headers.get("Retry-After")
                retry_after = float(retry_after_header) if retry_after_header else None
                if attempt < self._max_retries:
                    time.sleep(min(retry_after or 1.0, 5.0))
                    continue
                raise FlagsmithRateLimitError(
                    "Flagsmith rate limit reached. Try again shortly.",
                    retry_after=retry_after,
                )
            if 500 <= response.status_code < 600:
                if attempt < self._max_retries:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise FlagsmithUnavailableError(
                    f"Flagsmith returned HTTP {response.status_code} for {method} {path}."
                )

            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise FlagsmithError(
                    f"Flagsmith returned HTTP {response.status_code} for {method} {path}."
                ) from exc

            if response.status_code == 204 or not response.content:
                return None
            return response.json()

        raise FlagsmithUnavailableError(
            f"Flagsmith request failed after {self._max_retries + 1} attempts."
        ) from last_error

    @staticmethod
    def _results(payload: Any) -> list[dict[str, Any]]:
        if payload is None:
            return []
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            results = payload.get("results")
            if isinstance(results, list):
                return results
        return []

    def _get_paginated(
        self, path: str, params: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        collected: list[dict[str, Any]] = []
        query = dict(params or {})
        page = 1

        while page <= 50:
            query["page"] = page
            payload = self._request("GET", path, params=query)
            if isinstance(payload, list):
                collected.extend(payload)
                break

            collected.extend(self._results(payload))
            if not isinstance(payload, dict) or not payload.get("next"):
                break
            page += 1

        return collected

    # ------------------------------------------------------------------
    # Projects and environments
    # ------------------------------------------------------------------

    def list_projects(self) -> list[dict[str, Any]]:
        return self._get_paginated("/api/v1/projects/")

    def get_project(self, project_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/projects/{project_id}/")

    def list_environments(self, project_id: int | None = None) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        if project_id is not None:
            params["project"] = project_id
        return self._get_paginated("/api/v1/environments/", params=params)

    def get_environment(self, environment_api_key: str) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/environments/{environment_api_key}/")

    def get_environment_document(self, environment_api_key: str) -> dict[str, Any]:
        """Return the document used by SDK local evaluation.

        Verified endpoint: GET /api/v1/environments/{api_key}/document/
        """
        return self._request(
            "GET", f"/api/v1/environments/{environment_api_key}/document/"
        )

    # ------------------------------------------------------------------
    # Features, states, identities
    # ------------------------------------------------------------------

    def list_project_features(self, project_id: int) -> list[dict[str, Any]]:
        return self._get_paginated(f"/api/v1/projects/{project_id}/features/")

    def create_feature(
        self,
        project_id: int,
        *,
        name: str,
        default_enabled: bool = False,
        description: str = "",
        initial_value: Any = None,
        feature_type: str = "STANDARD",
    ) -> dict[str, Any]:
        """Create a project feature.

        Verified endpoint: POST /api/v1/projects/{project_pk}/features/
        Payload fields: name, type, default_enabled, description, initial_value.
        """
        payload: dict[str, Any] = {
            "name": name,
            "type": feature_type,
            "default_enabled": bool(default_enabled),
            "description": description,
        }
        if initial_value is not None:
            payload["initial_value"] = initial_value
        return self._request(
            "POST", f"/api/v1/projects/{project_id}/features/", json=payload
        )

    def list_feature_states(self, environment_api_key: str) -> list[dict[str, Any]]:
        return self._get_paginated(
            f"/api/v1/environments/{environment_api_key}/featurestates/"
        )

    def list_identities(
        self,
        environment_api_key: str,
        *,
        identifier: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        if identifier:
            params["identifier"] = identifier
        return self._get_paginated(
            f"/api/v1/environments/{environment_api_key}/identities/", params=params
        )

    def get_identity(
        self, environment_api_key: str, identifier: str
    ) -> dict[str, Any] | None:
        identities = self.list_identities(
            environment_api_key, identifier=identifier
        )
        for identity in identities:
            if identity.get("identifier") == identifier:
                return identity
        return identities[0] if identities else None

    # ------------------------------------------------------------------
    # Writes (only called after human approval)
    # ------------------------------------------------------------------

    def update_feature_state(
        self,
        environment_api_key: str,
        featurestate_id: int,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """PATCH a feature state.

        The caller must supply a payload that matches the published schema;
        this method deliberately does not guess field names.
        """
        return self._request(
            "PATCH",
            f"/api/v1/environments/{environment_api_key}/featurestates/{featurestate_id}/",
            json=payload,
        )
