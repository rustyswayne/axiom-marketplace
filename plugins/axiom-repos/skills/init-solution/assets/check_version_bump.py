"""Version check for this solution, called by the pull-requests pre-PR gate.

    python .teamwork/hooks/check_version_bump.py --base origin/main

Run it with this repo's own interpreter (its .venv, or ``uv run``), so an implementation
can import the solution's own code. Exit 0 means pass, exit 1 means problems were found.
Fetch the target branch first (``git fetch origin main``), because a stale ``origin/main``
pulls already-merged paths into the diff.

``changed_paths`` is what is committed on this branch since the merge base with ``--base``
(``git diff --name-only <merge-base> HEAD``). Uncommitted edits are not included, so
scratch changes cannot trigger a bump and an uncommitted version edit cannot satisfy it.

Scaffolded by axiom-repos:init-solution. It does nothing until you implement it:

1. Write this solution's rule in ``check_version_bump``. For example, compare a
   ``version.json`` or ``pyproject.toml`` with its content at ``base_ref``
   (``git show {base_ref}:version.json``), and require a bump when a versioned package's
   files are in ``changed_paths``. Keep it read-only: it must not rewrite any file.
2. Set ``IMPLEMENTED = True``.

A solution with no versioning can leave this file as it is. The gate then reports
"no version policy defined for this solution" and continues.
"""

from __future__ import annotations

import argparse
import subprocess
import sys

IMPLEMENTED = False


def check_version_bump(base_ref: str, changed_paths: list[str]) -> list[str]:
    """Return one message per missing or wrong version bump; [] means pass."""
    return []


def _changed_paths(base_ref: str) -> list[str]:
    merge_base = subprocess.run(
        ["git", "merge-base", base_ref, "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    diff = subprocess.run(
        ["git", "diff", "-z", "--name-only", "--no-renames", merge_base, "HEAD"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout
    return [path for path in diff.split("\0") if path]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check that changed packages bump their version.")
    parser.add_argument("--base", default="origin/main", help="ref to compare with (default: origin/main)")
    args = parser.parse_args(argv)

    if not IMPLEMENTED:
        print("no version policy defined for this solution")
        return 0

    problems = check_version_bump(args.base, _changed_paths(args.base))
    for problem in problems:
        print(f"[ERROR] {problem}")
    if problems:
        return 1

    print("[OK] version check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
