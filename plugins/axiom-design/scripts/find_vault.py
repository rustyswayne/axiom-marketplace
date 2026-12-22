# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Find the design vault for the current folder, and say which layout it uses.

    uv run "${CLAUDE_PLUGIN_ROOT}/scripts/find_vault.py"
    uv run "${CLAUDE_PLUGIN_ROOT}/scripts/find_vault.py" --vault "<folder>"

A vault's path differs from one workstation to the next, so it is never stored in the
repo. Each person keeps it in the repo's ``.claude/settings.local.json`` (not committed),
as an environment variable. The repo's committed ``.teamwork/project.json`` may say only
which vault it uses, and which variable holds the path:

    "vault": { "name": "my-project", "setting": "DESIGN_DOCS_VAULT" }

``name`` is the ``project`` value in the vault's ``_meta/vault.json``. ``setting`` is
optional and defaults to ``DESIGN_DOCS_VAULT``.

It looks in this order (ADR-004):

1. The working folder, or a parent, is a vault.
2. The environment variable named by ``vault.setting``.

A folder from the variable must be a design vault, or it is not used. Then, when the repo
names a vault, the folder found must be the schema v2 vault with that name. That stops a
path left over from another project, or from a legacy vault, from being used.

``--vault <folder>`` checks a folder a person has just given, before it is written to
their settings: it must be a vault, and its name must match the repo's.

Output, one ``key: value`` per line:

    vault: C:\\Users\\me\\OneDrive - Org\\Team\\my_vault
    layout: v2
    source: environment
    setting: DESIGN_DOCS_VAULT

``layout`` is ``v2`` when the vault has ``_meta/vault.json``, otherwise ``v1`` (the legacy
``Designs/``, ``ADRs/``, ``UX/`` layout). ``source`` is ``working folder``, ``environment``,
or ``--vault``. ``setting`` is the variable this repo reads.

Exit codes: 0 = found, 2 = bad arguments or bad config, 3 = not found (the message says
what to set), 4 = a vault was found but it is not the one this repo names (another
project's vault, or a legacy vault).
Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

DEFAULT_SETTING = "DESIGN_DOCS_VAULT"
V2_MARKER = ("_meta", "vault.json")
VARIABLE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
MAX_LEVELS = 25

FOUND, BAD_CONFIG, NOT_FOUND, WRONG_VAULT = 0, 2, 3, 4


class ConfigError(Exception):
    """``.teamwork/project.json`` has a ``vault`` entry that cannot be used."""


def layout_of(folder: Path) -> str:
    """``v2`` for a vault with ``_meta/vault.json``, otherwise ``v1``."""
    return "v2" if folder.joinpath(*V2_MARKER).is_file() else "v1"


def is_vault(folder: Path) -> bool:
    """A v2 vault, or a legacy one (an Obsidian vault that has ``Designs/``)."""
    if folder.joinpath(*V2_MARKER).is_file():
        return True
    return (folder / ".obsidian").is_dir() and (folder / "Designs").is_dir()


def vault_name(folder: Path) -> str | None:
    """The ``project`` value in a v2 vault's ``_meta/vault.json``, or ``None``."""
    try:
        data = json.loads(folder.joinpath(*V2_MARKER).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    name = data.get("project") if isinstance(data, dict) else None
    return name.strip() if isinstance(name, str) and name.strip() else None


def walk_up(start: Path):
    """``start`` and each parent, nearest first."""
    current = start
    for _ in range(MAX_LEVELS):
        yield current
        if current.parent == current:
            return
        current = current.parent


def enclosing_vault(start: Path) -> Path | None:
    return next((folder for folder in walk_up(start) if is_vault(folder)), None)


def repo_vault(start: Path) -> tuple[str | None, str]:
    """(the vault name the repo expects, the variable that holds its path).

    Read from ``vault`` in the nearest ``.teamwork/project.json``. With no file, or no
    ``vault`` entry, the name is ``None`` and the variable is ``DESIGN_DOCS_VAULT``.
    """
    config = next(
        (f / ".teamwork" / "project.json" for f in walk_up(start) if (f / ".teamwork" / "project.json").is_file()),
        None,
    )
    if config is None:
        return None, DEFAULT_SETTING
    try:
        data = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None, DEFAULT_SETTING
    vault = data.get("vault") if isinstance(data, dict) else None
    if not isinstance(vault, dict):
        return None, DEFAULT_SETTING

    for key in ("oneDrive", "path"):
        if key in vault:
            raise ConfigError(
                f"{config}: vault.{key} is not supported. A vault path differs per workstation, so it is "
                "never committed. Keep only vault.name (and vault.setting) there."
            )
    name = vault.get("name")
    name = name.strip() if isinstance(name, str) and name.strip() else None
    setting = vault.get("setting", DEFAULT_SETTING)
    if not isinstance(setting, str) or not VARIABLE_NAME.match(setting):
        raise ConfigError(f"{config}: vault.setting must be a variable name such as {DEFAULT_SETTING}")
    return name, setting


def find(start: Path, env: dict[str, str], setting: str) -> tuple[Path | None, str, list[str]]:
    """The vault, where it was found, and what was tried (for the not-found message)."""
    tried: list[str] = []
    inside = enclosing_vault(start)
    if inside is not None:
        return inside, "working folder", tried
    tried.append(f"{start} and its parents are not a vault")

    value = env.get(setting)
    if not value:
        tried.append(f"{setting} is not set")
        return None, "", tried
    candidate = Path(value).expanduser()
    if not candidate.is_dir():
        tried.append(f"{setting} is set to {value}, which is not a folder on this machine")
        return None, "", tried
    if not is_vault(candidate):
        # A folder one level too high, or an empty one, must not be written to as if it were a vault.
        tried.append(
            f"{setting} is set to {value}, which is not a design vault "
            "(no _meta/vault.json, and no .obsidian/ with Designs/)"
        )
        return None, "", tried
    return candidate, "environment", tried


def name_problem(vault: Path, expected: str | None) -> str | None:
    """Why ``vault`` is not the repo's vault, or ``None`` when it is, or cannot be told."""
    if not expected:
        return None
    actual = vault_name(vault)
    if actual is None:
        # Only a schema v2 vault has a name, so a repo that names its vault is not on this one.
        kind = "a legacy vault" if layout_of(vault) == "v1" else "a vault with no project name"
        return (
            f"the folder at {vault} is {kind}, but this repo's .teamwork/project.json "
            f"names the schema v2 vault '{expected}'"
        )
    if actual.lower() == expected.lower():
        return None
    return (
        f"the vault at {vault} is for the project '{actual}', but this repo's "
        f".teamwork/project.json names the vault '{expected}'"
    )


def settings_hint(setting: str) -> str:
    return (
        f'Add the vault folder to this repo\'s .claude/settings.local.json as "{setting}" under "env" '
        "(that file is personal and is not committed), then start a new session. "
        "The axiom-design:vault-init skill does this for you."
    )


def report(vault: Path, source: str, setting: str) -> None:
    print(f"vault: {vault}")
    print(f"layout: {layout_of(vault)}")
    print(f"source: {source}")
    print(f"setting: {setting}")


def main(argv: list[str] | None = None, env: dict[str, str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--start", help="folder to search from (default: the working folder)")
    parser.add_argument("--vault", metavar="FOLDER", help="check FOLDER as this repo's vault, before saving its path")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    env = dict(os.environ) if env is None else env
    start = Path(args.start).expanduser().resolve() if args.start else Path.cwd()
    try:
        expected, setting = repo_vault(start)
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return BAD_CONFIG

    if args.vault:
        vault = Path(args.vault).expanduser().resolve()
        if not is_vault(vault):
            print(
                f"error: {vault} is not a design vault (no _meta/vault.json, and no .obsidian/ with Designs/).",
                file=sys.stderr,
            )
            return NOT_FOUND
        source, tried = "--vault", []
    else:
        vault, source, tried = find(start, env, setting)

    if vault is None:
        print("error: no design vault found.", file=sys.stderr)
        for line in tried:
            print(f"  - {line}", file=sys.stderr)
        if expected:
            print(f"This repo uses the vault named '{expected}' (.teamwork/project.json).", file=sys.stderr)
        print(settings_hint(setting), file=sys.stderr)
        return NOT_FOUND

    problem = None if source == "working folder" else name_problem(vault, expected)
    if problem:
        print(f"error: {problem}.", file=sys.stderr)
        print(settings_hint(setting), file=sys.stderr)
        return WRONG_VAULT

    report(vault, source, setting)
    return FOUND


if __name__ == "__main__":
    sys.exit(main())
