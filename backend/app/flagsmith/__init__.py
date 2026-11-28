"""Flagsmith integration layer.

Everything in this package is server-side. No key or raw environment document
may be returned to the browser.
"""

from app.flagsmith.client import (
    FlagsmithAuthError,
    FlagsmithError,
    FlagsmithManagementClient,
    FlagsmithNotFoundError,
    FlagsmithRateLimitError,
    FlagsmithUnavailableError,
)
from app.flagsmith.snapshot import (
    FlagSummary,
    Snapshot,
    build_snapshot,
    canonical_json,
    document_hash,
    extract_flags,
    sanitize_environment_document,
)

__all__ = [
    "FlagsmithAuthError",
    "FlagsmithError",
    "FlagsmithManagementClient",
    "FlagsmithNotFoundError",
    "FlagsmithRateLimitError",
    "FlagsmithUnavailableError",
    "FlagSummary",
    "Snapshot",
    "build_snapshot",
    "canonical_json",
    "document_hash",
    "extract_flags",
    "sanitize_environment_document",
]
