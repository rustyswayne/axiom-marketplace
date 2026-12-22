# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Fail if a copy of a ux-flow template exists anywhere but the plugin's assets/templates/.

The `axiom-design` plugin is the only source of the ux-flow templates: the skill
always reads `skills/ux-flow/assets/templates/`, and vaults keep no copies. A second
copy (for example in an eval fixture vault) would silently go stale, so this check
rejects any file in the repo that has a template's name outside that folder.

    uv run scripts/check_templates.py

Exit codes: 0 = one copy of each template, 1 = stray copies found.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = (
    REPO_ROOT
    / "plugins"
    / "axiom-design"
    / "skills"
    / "ux-flow"
    / "assets"
    / "templates"
)


def stray_copies(repo_root: Path, templates: Path) -> list[Path]:
    """Every file under repo_root, outside templates/, named like one of its templates."""
    names = {p.name for p in templates.glob("*.md")}
    return sorted(
        p
        for p in repo_root.rglob("*.md")
        if p.name in names and p.parent != templates and ".git" not in p.parts
    )


def main() -> int:
    strays = stray_copies(REPO_ROOT, TEMPLATES)
    for p in strays:
        print(f"stray template copy: {p.relative_to(REPO_ROOT).as_posix()}")
    if strays:
        print(
            f"\n{len(strays)} copy(ies) outside {TEMPLATES.relative_to(REPO_ROOT).as_posix()}; delete them"
        )
        return 1
    print("[OK] each ux-flow template exists only in assets/templates/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
