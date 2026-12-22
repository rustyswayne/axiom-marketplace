# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Install the axiom marketplace plugins at user scope (Windows and macOS).

    uv run "$HOME/.claude/plugins/marketplaces/axiom/scripts/install.py"

Run it after ``claude plugin marketplace add <url>``. It is safe to run twice. It:

1. Adds the marketplace if Claude Code does not have it yet.
2. Backs up ``settings.json`` and merges in the marketplace entry (with ``autoUpdate``)
   and ``enabledPlugins``, keeping every other key. ``DESIGN_DOCS_VAULT`` is written only
   when ``--vault`` is given: each repo sets its own vault path in ``.claude/settings.local.json``. A value you set
   yourself (a plugin set to false, ``autoUpdate`` set to false) is left as it is.
3. Installs each plugin of the marketplace, and offers the official ``databricks`` plugin
   that ``axiom-databricks`` builds on.
4. Offers to remove skill copies left by ``ux-flow-skills/build.sh --install`` in the
   ``skills`` folder of the settings folder (never anywhere else).
5. Prints what changed and how to undo it.

The settings folder is ``$CLAUDE_CONFIG_DIR`` when set, otherwise ``~/.claude``. Standard
library only. It never writes a secret.

Exit codes: 0 = done (a step may have been skipped; see the summary), 1 = a step failed,
2 = could not start (no ``claude`` on PATH, or an unreadable ``settings.json``).
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE_JSON = REPO_ROOT / ".claude-plugin" / "marketplace.json"
MARKETPLACE_URL = "https://github.com/rustyswayne/axiom-marketplace"
MARKETPLACE_REF = "main"
VAULT_VAR = "DESIGN_DOCS_VAULT"
OFFICIAL_MARKETPLACE = "claude-plugins-official"
# The full HTTPS URL, not the owner/repo shorthand: the shorthand can clone over SSH, which
# fails on a machine with no GitHub SSH key.
OFFICIAL_MARKETPLACE_SOURCE = "https://github.com/anthropics/claude-plugins-official.git"
OFFICIAL_DATABRICKS = f"databricks@{OFFICIAL_MARKETPLACE}"
LEGACY_UX_SKILLS = ("ux-flow", "ux-flow-trace-check")


class SettingsError(Exception):
    """``settings.json`` cannot be read or has a value of the wrong type."""


# ---------------------------------------------------------------------------
# Pure helpers (covered by test_install.py)
# ---------------------------------------------------------------------------


def config_dir(env: dict[str, str], home: Path) -> Path:
    """The Claude Code settings folder: ``$CLAUDE_CONFIG_DIR`` or ``~/.claude``."""
    override = env.get("CLAUDE_CONFIG_DIR")
    return Path(override) if override else home / ".claude"


def read_marketplace(path: Path) -> tuple[str, list[str]]:
    """The marketplace name and its plugin ids (``plugin@marketplace``), from marketplace.json."""
    data = json.loads(path.read_text(encoding="utf-8"))
    name = data["name"]
    return name, [f"{plugin['name']}@{name}" for plugin in data.get("plugins", [])]


def load_settings(path: Path) -> dict:
    """The parsed settings file, ``{}`` if it does not exist. Raises ``SettingsError`` if unusable."""
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SettingsError(f"cannot read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise SettingsError(f"{path} must hold a JSON object")
    return data


def _section(parent: dict, key: str) -> dict:
    value = parent.setdefault(key, {})
    if not isinstance(value, dict):
        raise SettingsError(f"'{key}' in settings.json must be an object, not {type(value).__name__}")
    return value


def merge_settings(
    settings: dict,
    *,
    marketplace: str,
    url: str,
    plugin_ids: list[str],
    vault: str | None,
) -> tuple[dict, list[str]]:
    """The settings with the marketplace, plugins, and vault merged in, and what changed.

    Never removes a key. A value the engineer set is kept: a plugin already present in
    ``enabledPlugins`` (even as false) and an ``autoUpdate`` already present (even false).
    """
    merged = copy.deepcopy(settings)
    changes: list[str] = []

    markets = _section(merged, "extraKnownMarketplaces")
    entry = markets.get(marketplace)
    if entry is None:
        markets[marketplace] = {
            "source": {"source": "git", "url": url, "ref": MARKETPLACE_REF},
            "autoUpdate": True,
        }
        changes.append(f"added marketplace '{marketplace}' with autoUpdate on")
    elif not isinstance(entry, dict):
        raise SettingsError(f"extraKnownMarketplaces.{marketplace} must be an object")
    elif "autoUpdate" not in entry:
        entry["autoUpdate"] = True
        changes.append(f"turned autoUpdate on for marketplace '{marketplace}'")

    enabled = _section(merged, "enabledPlugins")
    for plugin_id in plugin_ids:
        if plugin_id not in enabled:
            enabled[plugin_id] = True
            changes.append(f"enabled {plugin_id}")

    if vault is not None:
        env = _section(merged, "env")
        if env.get(VAULT_VAR) != vault:
            env[VAULT_VAR] = vault
            changes.append(f"set {VAULT_VAR} to {vault}")

    return merged, changes


def vault_problems(path: str) -> tuple[bool, list[str]]:
    """Whether ``path`` is a usable vault folder, and warnings about it."""
    folder = Path(path).expanduser()
    if not folder.is_dir():
        return False, [f"{folder} is not a folder"]
    warnings = []
    is_v2 = (folder / "_meta" / "vault.json").is_file() or (folder / "_meta" / "schema.md").is_file()
    if not is_v2 and not (folder / "Designs").is_dir():
        warnings.append(
            f"{folder} has no _meta/vault.json (schema v2) and no Designs/ folder (legacy), "
            "so it may not be a design vault"
        )
    return True, warnings


def backup_path(settings_path: Path, now: dt.datetime) -> Path:
    return settings_path.with_name(f"{settings_path.name}.bak-{now:%Y%m%d-%H%M%S}")


def legacy_skill_dirs(config_folder: Path) -> list[Path]:
    """Copies of the UX skills that ``build.sh --install`` left in ``{config folder}/skills``.

    The folder is the one Claude Code loads skills from (``$CLAUDE_CONFIG_DIR`` or
    ``~/.claude``), so a run against a throwaway config never looks at the real one.
    """
    base = config_folder / "skills"
    return [base / name for name in LEGACY_UX_SKILLS if (base / name / "SKILL.md").is_file()]


def _make_writable(func, path, _error) -> None:
    """``shutil.rmtree`` error handler: clear a read-only flag (Windows) and retry."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def remove_folder(path: Path) -> None:
    """Remove a folder, or just the link if it is a symlink. Raises ``OSError`` if it cannot."""
    if path.is_symlink():
        path.unlink()
        return
    handler = {"onexc": _make_writable} if sys.version_info >= (3, 12) else {"onerror": _make_writable}
    shutil.rmtree(path, **handler)


def finished_ok(result: subprocess.CompletedProcess[str]) -> bool:
    """Whether a ``claude plugin`` command worked. "Already exists" counts, so a re-run is safe."""
    if result.returncode == 0:
        return True
    return "already" in f"{result.stdout} {result.stderr}".lower()


# ---------------------------------------------------------------------------
# Steps that touch the machine
# ---------------------------------------------------------------------------


def say(message: str = "") -> None:
    print(message, flush=True)


def ask(question: str, *, default: bool, assume_yes: bool) -> bool:
    """A yes/no question. ``--yes`` and a non-interactive run take the default."""
    if assume_yes:
        return default
    if not sys.stdin.isatty():
        say(f"{question} -> {'yes' if default else 'no'} (not interactive)")
        return default
    suffix = "[Y/n]" if default else "[y/N]"
    answer = input(f"{question} {suffix} ").strip().lower()
    return default if not answer else answer.startswith("y")


def run_claude(claude: str, *args: str, timeout: int = 180) -> subprocess.CompletedProcess[str]:
    """Run the claude CLI. A timeout is a failed result (exit 124), not an exception."""
    command = [claude, *args]
    try:
        return subprocess.run(
            command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, check=False
        )
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(command, 124, "", f"timed out after {timeout} seconds")


def claude_json(claude: str, *args: str) -> list[dict] | None:
    """The JSON list a ``claude ... --json`` command prints, or ``None`` if it could not be read.

    ``None`` is not the same as an empty list: a CLI without ``--json``, a failed command, or
    output that is not a list must not look like "nothing is installed".
    """
    result = run_claude(claude, *args, "--json")
    if result.returncode != 0:
        return None
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, list) else None


def existing_vault_note(existing: str) -> str:
    """What to tell someone whose settings already hold ``DESIGN_DOCS_VAULT``.

    People who installed before schema v2 have a legacy vault here. It stays, but a repo
    that names a v2 vault will not use it, so say what it is and what to do.
    """
    folder = Path(existing).expanduser()
    if not folder.is_dir():
        return (
            f"[WARN] {VAULT_VAR} is set to {existing}, which is not a folder on this machine. "
            "Skills will not find a vault through it: fix it or remove it."
        )
    if (folder / "_meta" / "vault.json").is_file():
        return (
            f"{VAULT_VAR} is set to {existing}; keeping it as your default. "
            "A repo's own .claude/settings.local.json overrides it for that repo."
        )
    if (folder / "Designs").is_dir():
        return (
            f"{VAULT_VAR} is set to {existing}, a legacy vault; keeping it. A repo that names a schema v2 vault "
            "will not use it: run the axiom-design:vault-init skill in that repo to link your workstation."
        )
    return (
        f"[WARN] {VAULT_VAR} is set to {existing}, which does not look like a design vault "
        "(no _meta/vault.json and no Designs/). Skills will not use it: fix it or remove it."
    )


def choose_vault(args: argparse.Namespace, settings: dict) -> str | None:
    """The vault to write as the user-wide default, or ``None`` to leave ``DESIGN_DOCS_VAULT`` as it is.

    Each repo sets its own vault path in ``.claude/settings.local.json`` (the vault-init
    skill writes it), so the installer never asks for one. ``--vault`` still sets the
    variable in the user settings, as the default for a repo that sets none.
    """
    if args.vault:
        ok, warnings = vault_problems(args.vault)
        if not ok:
            say(f"[WARN] --vault: {warnings[0]}; {VAULT_VAR} left as it is")
            return None
        for warning in warnings:
            say(f"[WARN] {warning}")
        return str(Path(args.vault).expanduser().resolve())

    env = settings.get("env")
    existing = env.get(VAULT_VAR) if isinstance(env, dict) else None
    if isinstance(existing, str) and existing:
        say(existing_vault_note(existing))
    return None


def write_settings(path: Path, settings: dict, now: dt.datetime) -> Path | None:
    """Back up the current file (if any) and write ``settings`` atomically. Returns the backup."""
    path.parent.mkdir(parents=True, exist_ok=True)
    backup = None
    if path.exists():
        backup = backup_path(path, now)
        shutil.copy2(path, backup)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temp, path)
    return backup


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--vault", help=f"full path of a design vault, written to {VAULT_VAR} as your default")
    # The installer no longer asks for a vault. The flag is still accepted, so an old command runs.
    parser.add_argument("--skip-vault", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--yes", action="store_true", help="accept the defaults and do not prompt (never deletes a folder)")
    parser.add_argument("--dry-run", action="store_true", help="show what would change and change nothing")
    # No plugin needs a package feed any more. The flag is still accepted, so an old command runs.
    parser.add_argument("--skip-feed-check", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    home = Path.home()
    settings_path = config_dir(dict(os.environ), home) / "settings.json"
    marketplace, plugin_ids = read_marketplace(MARKETPLACE_JSON)

    claude = shutil.which("claude")
    if claude is None:
        say("[ERROR] 'claude' is not on PATH. Install Claude Code first, then run this again.")
        return 2

    # Check the settings file (its shape too) before anything changes, so that "nothing was
    # changed" is true when this stops the run.
    try:
        settings = load_settings(settings_path)
        merge_settings(settings, marketplace=marketplace, url=MARKETPLACE_URL, plugin_ids=plugin_ids, vault=None)
    except SettingsError as exc:
        say(f"[ERROR] {exc}. Fix or move the file, then run this again. Nothing was changed.")
        return 2

    failures: list[str] = []
    notes: list[str] = []
    dry = args.dry_run
    marketplace_added = False
    say(f"Settings file: {settings_path}" + ("   (dry run: nothing will be changed)" if dry else ""))

    # 1. The marketplace must be known to Claude Code before plugins can be installed.
    listed = claude_json(claude, "plugin", "marketplace", "list")
    if listed is None:
        say("[WARN] could not read the marketplace list from claude; carrying on (adding an existing marketplace is harmless)")
    known = {m.get("name") for m in listed or []}
    if marketplace not in known:
        if dry:
            say(f"[DRY] would run: claude plugin marketplace add {MARKETPLACE_URL}")
        else:
            say(f"Adding marketplace '{marketplace}' ...")
            result = run_claude(claude, "plugin", "marketplace", "add", MARKETPLACE_URL)
            if not finished_ok(result):
                say(f"[ERROR] marketplace add failed: {result.stderr.strip() or result.stdout.strip()}")
                say("        Check that 'git ls-remote' works for the marketplace URL (see the README), then run this again.")
                return 1
            known.add(marketplace)
            marketplace_added = True
            try:
                settings = load_settings(settings_path)  # the CLI just wrote this file
            except SettingsError as exc:
                say(f"[ERROR] The marketplace was added, but {exc}. Fix or move the file, then run this again.")
                return 1

    # 2. Merge settings.
    vault = choose_vault(args, settings)
    try:
        merged, changes = merge_settings(
            settings, marketplace=marketplace, url=MARKETPLACE_URL, plugin_ids=plugin_ids, vault=vault
        )
    except SettingsError as exc:
        if marketplace_added:
            say(f"[ERROR] The marketplace was added, but {exc}. settings.json was not changed. Fix it, then run this again.")
            return 1
        say(f"[ERROR] {exc}. Nothing was changed.")
        return 2

    backup: Path | None = None
    if changes:
        if dry:
            for change in changes:
                say(f"[DRY] settings.json: {change}")
        else:
            backup = write_settings(settings_path, merged, dt.datetime.now())
            for change in changes:
                say(f"[OK] {change}")
    else:
        say("[OK] settings.json already has everything it needs")

    # 3. Install the plugins.
    # Installed at any scope counts: a second copy at user scope would load its skills twice.
    listed_plugins = claude_json(claude, "plugin", "list")
    if listed_plugins is None:
        say("[WARN] could not read the plugin list from claude; installing every plugin (one already installed is left as it is)")
    installed = {p.get("id"): p.get("scope", "user") for p in listed_plugins or []}
    wanted = list(plugin_ids)
    if OFFICIAL_DATABRICKS not in installed and ask(
        f"Also install the official Databricks plugin ({OFFICIAL_DATABRICKS}), which axiom-databricks builds on?",
        default=True,
        assume_yes=args.yes or dry,
    ):
        wanted.append(OFFICIAL_DATABRICKS)
        # A fresh Claude Code config may not know the official marketplace yet.
        if OFFICIAL_MARKETPLACE not in known:
            if dry:
                say(f"[DRY] would run: claude plugin marketplace add {OFFICIAL_MARKETPLACE_SOURCE}")
            else:
                result = run_claude(claude, "plugin", "marketplace", "add", OFFICIAL_MARKETPLACE_SOURCE)
                if finished_ok(result):
                    known.add(OFFICIAL_MARKETPLACE)
                else:
                    say(f"[WARN] could not add the official marketplace ({OFFICIAL_MARKETPLACE_SOURCE}); skipping the Databricks plugin")
                    wanted.remove(OFFICIAL_DATABRICKS)
                    notes.append("official databricks plugin not installed: run 'claude plugin install " + OFFICIAL_DATABRICKS + "' yourself")

    for plugin_id in wanted:
        if plugin_id in installed:
            say(f"[OK] {plugin_id} is already installed ({installed[plugin_id]} scope)")
        elif dry:
            say(f"[DRY] would run: claude plugin install {plugin_id} --scope user")
        else:
            result = run_claude(claude, "plugin", "install", plugin_id, "--scope", "user")
            if finished_ok(result):
                say(f"[OK] installed {plugin_id}")
                continue
            detail = (result.stderr.strip() or result.stdout.strip()).splitlines()[:1]
            reason = detail[0] if detail else "unknown error"
            if plugin_id == OFFICIAL_DATABRICKS:  # optional: a note, not a failed run
                say(f"[WARN] could not install {plugin_id}: {reason}")
                notes.append(f"official databricks plugin not installed: run 'claude plugin install {plugin_id}' yourself")
            else:
                say(f"[ERROR] could not install {plugin_id}: {reason}")
                failures.append(plugin_id)

    # 4. Old copies of the UX skills.
    for folder in legacy_skill_dirs(settings_path.parent):
        if dry:
            say(f"[DRY] found old copy {folder}; would ask to remove it")
        elif args.yes:
            say(f"[WARN] old copy {folder} will load beside the plugin's version. Delete it yourself, or run without --yes to be asked.")
            notes.append(f"old copy {folder} left in place")
        elif ask(f"Found an old copy of a UX skill at {folder}. It would load beside the plugin's version. Remove it?", default=False, assume_yes=False):
            try:
                remove_folder(folder)
            except OSError as exc:
                say(f"[WARN] could not remove {folder}: {exc}")
                notes.append(f"old copy {folder} could not be removed: delete it yourself")
            else:
                say(f"[OK] removed {folder}")
        else:
            notes.append(f"old copy {folder} left in place")

    # 5. Summary.
    say()
    say("Done." if not failures else f"Finished with {len(failures)} failure(s): {', '.join(failures)}")
    for note in notes:
        say(f"  note: {note}")
    if backup:
        say(f"Undo the settings change: copy {backup} back over {settings_path}.")
    say(f"Remove everything: claude plugin marketplace remove {marketplace}")
    say("Start a new Claude Code session (or run /reload-plugins) to use the plugins.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
