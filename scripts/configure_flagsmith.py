#!/usr/bin/env python
"""Write Flagsmith credentials into the repository-root .env without echoing them.

Usage:
    .\\.venv\\Scripts\\python.exe .\\scripts\\configure_flagsmith.py

The values are read with getpass, so they are not printed to the terminal or
shell history. Existing unrelated lines in .env are preserved.
"""

from __future__ import annotations

import getpass
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = REPO_ROOT / ".env"
EXAMPLE_PATH = REPO_ROOT / ".env.example"

FIELDS = (
    ("FLAGSMITH_API_TOKEN", "Organisation Management API token", True),
    ("FLAGSMITH_SERVER_KEY", "server-side SDK key", True),
    (
        "FLAGSMITH_ENVIRONMENT_API_KEY",
        "environment api_key (optional; press Enter to resolve by name)",
        False,
    ),
)


def _upsert(content: str, key: str, value: str) -> str:
    pattern = re.compile(rf"^{re.escape(key)}=.*$", re.MULTILINE)
    replacement = f"{key}={value}"
    if pattern.search(content):
        return pattern.sub(lambda _: replacement, content, count=1)
    if content and not content.endswith("\n"):
        content += "\n"
    return content + replacement + "\n"


def main() -> int:
    if not ENV_PATH.exists():
        if not EXAMPLE_PATH.exists():
            print("Neither .env nor .env.example exists.", file=sys.stderr)
            return 2
        ENV_PATH.write_text(EXAMPLE_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        print(f"Created {ENV_PATH.name} from .env.example.")

    content = ENV_PATH.read_text(encoding="utf-8")

    for key, label, required in FIELDS:
        while True:
            value = getpass.getpass(f"{label}: ").strip()
            if value:
                break
            if not required:
                break
            print("A value is required. Press Ctrl+C to cancel.", file=sys.stderr)

        if value:
            content = _upsert(content, key, value)
            print(f"  {key}: saved ({len(value)} characters)")
        else:
            print(f"  {key}: left blank")

    ENV_PATH.write_text(content, encoding="utf-8")
    print(f"\nUpdated {ENV_PATH}")
    print("Next: .\\.venv\\Scripts\\python.exe .\\scripts\\verify_flagsmith.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
