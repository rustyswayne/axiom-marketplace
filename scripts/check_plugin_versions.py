# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""PR gate: a changed plugin must bump its own version and add a changelog entry.

Claude Code updates an installed plugin only when its ``version`` in ``plugin.json``
changes, so a merge that touches a plugin without a bump reaches nobody. This check
compares the working tree with the merge base of ``--base`` (default ``origin/main``):

* Every plugin with a changed file under ``plugins/{plugin}/`` must have a higher
  semver ``version`` in its ``plugin.json`` than at the base. A new plugin only needs
  a valid ``version``.
* ``CHANGELOG.md`` must have a ``### {version}`` entry under that plugin's
  ``## {plugin}`` heading.
* No ``.claude-plugin/marketplace.json`` entry may set ``version``: ``plugin.json``
  wins, and setting both is ambiguous.

This covers the marketplace's own plugins only. A solution repo's version check is
that solution's own hook (``.teamwork/hooks/check_version_bump.py``).

    uv run scripts/check_plugin_versions.py [--base origin/main]

Exit codes: 0 = pass, 1 = problems found, 2 = bad invocation (not a git repo, or an
unknown base ref).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGINS_DIR = "plugins"
MANIFEST = ".claude-plugin/plugin.json"
SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def parse_semver(value: object) -> tuple[int, int, int] | None:
    """``"1.2.3"`` as ``(1, 2, 3)``, or ``None`` if it is not plain ``major.minor.patch``."""
    m = SEMVER_RE.match(value) if isinstance(value, str) else None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def changed_plugins(changed_paths: list[str]) -> set[str]:
    """Names of the plugins that have a changed file under ``plugins/{plugin}/``."""
    names = set()
    for path in changed_paths:
        parts = path.replace("\\", "/").split("/")
        if len(parts) > 2 and parts[0] == PLUGINS_DIR:
            names.add(parts[1])
    return names


def changelog_has(changelog: str, plugin: str, version: str) -> bool:
    """Whether ``## {plugin}`` has a ``### {version}`` heading before the next ``## ``."""
    in_plugin = False
    for line in changelog.splitlines():
        if line.startswith("## "):
            in_plugin = line[3:].strip() == plugin
        elif in_plugin and re.match(rf"^###\s+{re.escape(version)}(\s|$)", line):
            return True
    return False


def problems(
    changed: set[str],
    base_versions: dict[str, str | None],
    head_versions: dict[str, str | None],
    changelog: str,
) -> list[str]:
    """One message per violation. ``base_versions`` lacks a plugin that is new in this change."""
    out = []
    for plugin in sorted(changed):
        if plugin not in head_versions:
            continue  # the plugin was removed in this change; nothing to bump

        head = head_versions[plugin]
        head_ver = parse_semver(head)
        if head_ver is None:
            out.append(f"{plugin}: version {head!r} in {MANIFEST} is missing or not major.minor.patch")
            continue

        if plugin in base_versions:
            base = base_versions[plugin]
            base_ver = parse_semver(base)
            # A base version that is missing or not major.minor.patch cannot be compared.
            # That is not a gap: head_ver is valid (checked above), so it differs from
            # the base and the version did change, which is what the gate asks for.
            if base_ver is not None and head_ver <= base_ver:
                out.append(
                    f"{plugin}: changed, but version {head} is not higher than {base} on the base; "
                    f"bump version in plugins/{plugin}/{MANIFEST}"
                )

        if not changelog_has(changelog, plugin, head):
            out.append(f"{plugin}: CHANGELOG.md has no '### {head}' entry under '## {plugin}'")

    return out


def marketplace_problems(marketplace: dict) -> list[str]:
    """Entries in ``marketplace.json`` that set ``version``."""
    return [
        f"marketplace.json: plugin {p.get('name', '?')!r} sets version; set it in plugin.json only"
        for p in marketplace.get("plugins", [])
        if "version" in p
    ]


def split_z(output: str) -> list[str]:
    """Paths from NUL-separated git output (``-z``), which never quotes a path.

    Without ``-z``, git wraps a path with non-ASCII characters in double quotes and
    writes each such character as an octal escape, so ``plugins/...`` would not match
    and a changed plugin would pass without a bump.
    """
    return [p for p in output.split("\0") if p]


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, encoding="utf-8", check=False
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def _version_of(manifest_text: str) -> str | None:
    try:
        version = json.loads(manifest_text).get("version")
    except (json.JSONDecodeError, AttributeError):
        return None
    return version if isinstance(version, str) else None


def collect(base: str) -> tuple[set[str], dict, dict]:
    """Changed plugin names, and each plugin's version at the merge base and now."""
    merge_base = _git("merge-base", base, "HEAD").strip()
    tracked = split_z(_git("diff", "-z", "--name-only", "--no-renames", merge_base))
    untracked = split_z(_git("ls-files", "-z", "--others", "--exclude-standard"))
    changed = changed_plugins(tracked + untracked)

    base_versions: dict[str, str | None] = {}
    for line in split_z(_git("ls-tree", "-r", "-z", "--name-only", merge_base, f"{PLUGINS_DIR}/")):
        parts = line.split("/")
        if len(parts) == 4 and line.endswith(f"/{MANIFEST}"):
            base_versions[parts[1]] = _version_of(_git("show", f"{merge_base}:{line}"))

    head_versions: dict[str, str | None] = {}
    for manifest in sorted((REPO_ROOT / PLUGINS_DIR).glob(f"*/{MANIFEST}")):
        head_versions[manifest.parent.parent.name] = _version_of(manifest.read_text(encoding="utf-8"))

    # A changed plugin folder with no plugin.json is a plugin with a missing version.
    for name in changed:
        if (REPO_ROOT / PLUGINS_DIR / name).is_dir():
            head_versions.setdefault(name, None)

    return changed, base_versions, head_versions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--base", default="origin/main", help="ref to compare with (default: origin/main)")
    args = parser.parse_args(argv)

    try:
        changed, base_versions, head_versions = collect(args.base)
    except (RuntimeError, OSError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    manifest_path = REPO_ROOT / ".claude-plugin" / "marketplace.json"
    marketplace = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}

    found = problems(changed, base_versions, head_versions, changelog) + marketplace_problems(marketplace)
    for line in found:
        print(f"[ERROR] {line}")

    if found:
        print(f"\n{len(found)} problem(s). See CONTRIBUTING.md, 'Version and changelog'.")
        return 1

    if changed:
        print(f"[OK] version bumped and changelogged for: {', '.join(sorted(changed))}")
    else:
        print("[OK] no plugin changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
