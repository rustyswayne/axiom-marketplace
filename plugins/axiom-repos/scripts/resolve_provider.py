# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Print the repository's provider (ado or github) and its settings file path."""

from __future__ import annotations

import json
from pathlib import Path


SETTINGS = Path(".teamwork/project.json")
SETUP_MESSAGE = (
    "Repository provider is not configured. Run axiom-repos:init-solution "
    "to set up GitHub or Azure DevOps."
)


def main() -> int:
    current = Path.cwd()
    # Match the search depth used by story-author's write helper.
    for directory in (current, *current.parents[:9]):
        path = directory / SETTINGS
        try:
            settings = json.loads(path.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            continue
        except (OSError, ValueError, RecursionError):
            print(f"Could not load {path}. Check that it is readable JSON.")
            return 1
        break
    else:
        print(SETUP_MESSAGE)
        return 1

    if not isinstance(settings, dict):
        print(f"Expected a JSON object in {path}.")
        return 1

    if "provider" not in settings:
        if "organization" not in settings:
            print(f"{SETUP_MESSAGE} Settings file: {path}")
            return 1
        provider = "ado"
    else:
        provider = settings["provider"]

    if provider in ("ado", "github"):
        print(provider, path, sep="\n")
        return 0

    print(f"Invalid provider in {path}. Use 'ado' or 'github'.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
