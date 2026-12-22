# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Allow the Azure DevOps workflow to run only for Azure DevOps repositories."""

from __future__ import annotations

import json
from pathlib import Path


SETTINGS = Path(".teamwork/project.json")
SETUP_MESSAGE = (
    "Repository provider is not configured. Run axiom-ado:init-solution "
    "to set up GitHub or Azure DevOps."
)


def main() -> int:
    try:
        settings = json.loads(SETTINGS.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        print(SETUP_MESSAGE)
        return 1
    except (OSError, UnicodeError, ValueError, RecursionError):
        print(f"Could not load {SETTINGS.as_posix()}. Check that it is readable JSON.")
        return 1

    if not isinstance(settings, dict):
        print(f"Expected a JSON object in {SETTINGS.as_posix()}.")
        return 1

    if "provider" not in settings:
        if "organization" in settings:
            print("ado")
            return 0
        print(SETUP_MESSAGE)
        return 1

    provider = settings["provider"]
    if provider == "ado":
        print("ado")
        return 0
    if provider == "github":
        print(
            "GitHub setup is available through axiom-ado:init-solution. "
            "This GitHub workflow is planned for a later release."
        )
        return 1

    print(f"Invalid provider in {SETTINGS.as_posix()}. Use 'ado' or 'github'.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
