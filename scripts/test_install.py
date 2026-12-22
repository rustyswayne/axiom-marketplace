# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Tests for scripts/install.py (stdlib only; nothing here touches real settings or the network).

    uv run scripts/test_install.py
"""

from __future__ import annotations

import contextlib
import datetime as dt
import io
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import install  # noqa: E402

URL = "https://example.invalid/_git/market"
IDS = ["a@market", "b@market"]


def merged(settings: dict, vault: str | None = None) -> tuple[dict, list[str]]:
    return install.merge_settings(settings, marketplace="market", url=URL, plugin_ids=IDS, vault=vault)


class Helpers(unittest.TestCase):
    def test_config_dir_prefers_the_override(self):
        home = Path("/home/x")
        self.assertEqual(install.config_dir({}, home), home / ".claude")
        self.assertEqual(install.config_dir({"CLAUDE_CONFIG_DIR": "/tmp/cfg"}, home), Path("/tmp/cfg"))

    def test_marketplace_json_lists_every_plugin_dir(self):
        name, ids = install.read_marketplace(install.MARKETPLACE_JSON)
        self.assertEqual(name, "axiom")
        on_disk = sorted(p.name for p in (install.REPO_ROOT / "plugins").iterdir() if p.is_dir())
        self.assertEqual(sorted(i.split("@")[0] for i in ids), on_disk)
        self.assertTrue(all(i.endswith("@axiom") for i in ids))

    def test_backup_path_keeps_the_name_and_adds_a_stamp(self):
        out = install.backup_path(Path("/c/settings.json"), dt.datetime(2026, 11, 12, 9, 8, 7))
        self.assertEqual(out.name, "settings.json.bak-20261112-090807")


class Merge(unittest.TestCase):
    def test_empty_settings_get_everything(self):
        out, changes = merged({}, vault="/v")
        self.assertEqual(out["extraKnownMarketplaces"]["market"]["autoUpdate"], True)
        self.assertEqual(out["extraKnownMarketplaces"]["market"]["source"]["url"], URL)
        self.assertEqual(out["enabledPlugins"], {"a@market": True, "b@market": True})
        self.assertEqual(out["env"]["DESIGN_DOCS_VAULT"], "/v")
        self.assertEqual(len(changes), 4)

    def test_other_keys_are_kept_and_input_is_not_mutated(self):
        original = {"model": "x", "env": {"A": "1"}, "enabledPlugins": {"z@other": True}}
        snapshot = json.loads(json.dumps(original))
        out, _ = merged(original, vault="/v")
        self.assertEqual(original, snapshot)
        self.assertEqual(out["model"], "x")
        self.assertEqual(out["env"]["A"], "1")
        self.assertTrue(out["enabledPlugins"]["z@other"])

    def test_second_run_changes_nothing(self):
        first, _ = merged({}, vault="/v")
        second, changes = merged(first, vault="/v")
        self.assertEqual(second, first)
        self.assertEqual(changes, [])

    def test_a_plugin_the_engineer_turned_off_stays_off(self):
        out, changes = merged({"enabledPlugins": {"a@market": False}})
        self.assertIs(out["enabledPlugins"]["a@market"], False)
        self.assertFalse(any("a@market" in c for c in changes))
        self.assertIs(out["enabledPlugins"]["b@market"], True)

    def test_existing_marketplace_entry_only_gains_autoupdate(self):
        entry = {"source": {"source": "git", "url": "https://other.invalid/x"}}
        out, changes = merged({"extraKnownMarketplaces": {"market": entry}})
        self.assertEqual(out["extraKnownMarketplaces"]["market"]["source"], entry["source"])
        self.assertIs(out["extraKnownMarketplaces"]["market"]["autoUpdate"], True)
        self.assertTrue(any("autoUpdate" in c for c in changes))

    def test_autoupdate_the_engineer_turned_off_stays_off(self):
        out, _ = merged({"extraKnownMarketplaces": {"market": {"source": {}, "autoUpdate": False}}})
        self.assertIs(out["extraKnownMarketplaces"]["market"]["autoUpdate"], False)

    def test_no_vault_leaves_env_alone(self):
        out, _ = merged({}, vault=None)
        self.assertNotIn("env", out)

    def test_wrong_types_are_reported(self):
        for bad in ({"enabledPlugins": []}, {"extraKnownMarketplaces": {"market": 3}}, {"env": "x"}):
            with self.assertRaises(install.SettingsError):
                merged(bad, vault="/v")


class Files(unittest.TestCase):
    def test_load_settings_cases(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            self.assertEqual(install.load_settings(path), {})
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaises(install.SettingsError):
                install.load_settings(path)
            path.write_text("[]", encoding="utf-8")
            with self.assertRaises(install.SettingsError):
                install.load_settings(path)

    def test_write_settings_backs_up_the_old_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sub" / "settings.json"
            self.assertIsNone(install.write_settings(path, {"a": 1}, dt.datetime(2026, 1, 2, 3, 4, 5)))
            backup = install.write_settings(path, {"a": 2}, dt.datetime(2026, 1, 2, 3, 4, 6))
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"a": 2})
            self.assertEqual(json.loads(backup.read_text(encoding="utf-8")), {"a": 1})
            self.assertFalse(path.with_name("settings.json.tmp").exists())

    def test_vault_problems(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(install.vault_problems(str(Path(d) / "missing"))[0], False)
            ok, warnings = install.vault_problems(d)
            self.assertTrue(ok)
            self.assertEqual(len(warnings), 1)
            self.assertIn("_meta/vault.json", warnings[0])
            (Path(d) / "Designs").mkdir()
            self.assertEqual(install.vault_problems(d), (True, []))

    def test_a_schema_v2_vault_needs_no_designs_folder(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "_meta").mkdir()
            (Path(d) / "_meta" / "vault.json").write_text("{}", encoding="utf-8")
            self.assertEqual(install.vault_problems(d), (True, []))

    def test_legacy_skill_dirs_need_a_skill_file(self):
        with tempfile.TemporaryDirectory() as d:
            skills = Path(d) / "skills"
            (skills / "ux-flow").mkdir(parents=True)
            (skills / "ux-flow" / "SKILL.md").write_text("x", encoding="utf-8")
            (skills / "ux-flow-trace-check").mkdir()
            self.assertEqual(install.legacy_skill_dirs(Path(d)), [skills / "ux-flow"])

    def test_remove_folder_removes_a_tree_with_a_read_only_file(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / "skill"
            folder.mkdir()
            locked = folder / "SKILL.md"
            locked.write_text("x", encoding="utf-8")
            locked.chmod(stat.S_IREAD)
            install.remove_folder(folder)
            self.assertFalse(folder.exists())

    def test_remove_folder_removes_only_the_link_of_a_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "real"
            target.mkdir()
            (target / "keep.txt").write_text("x", encoding="utf-8")
            link = Path(d) / "link"
            try:
                link.symlink_to(target, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("this machine cannot create symlinks")
            install.remove_folder(link)
            self.assertFalse(link.exists() or link.is_symlink())
            self.assertTrue((target / "keep.txt").exists())

    def test_finished_ok_accepts_already_exists(self):
        self.assertTrue(install.finished_ok(mock.Mock(returncode=0, stdout="", stderr="")))
        self.assertTrue(install.finished_ok(mock.Mock(returncode=1, stdout="", stderr="Marketplace is Already added")))
        self.assertFalse(install.finished_ok(mock.Mock(returncode=1, stdout="", stderr="no such plugin")))


class Cli(unittest.TestCase):
    def test_a_timeout_is_a_failed_result_not_an_exception(self):
        with mock.patch("install.subprocess.run", side_effect=install.subprocess.TimeoutExpired("claude", 5)):
            result = install.run_claude("claude", "plugin", "list", timeout=5)
        self.assertEqual(result.returncode, 124)
        self.assertIn("timed out after 5 seconds", result.stderr)

    def test_claude_json_is_none_when_it_cannot_be_read(self):
        def run(stdout, rc=0):
            return mock.Mock(returncode=rc, stdout=stdout, stderr="")

        for result in (run("[]", rc=1), run("warning: x\n[]"), run('{"a": 1}'), run("")):
            with mock.patch("install.run_claude", return_value=result):
                self.assertIsNone(install.claude_json("claude", "plugin", "list"))
        with mock.patch("install.run_claude", return_value=run('[{"id": "a"}]')):
            self.assertEqual(install.claude_json("claude", "plugin", "list"), [{"id": "a"}])
        with mock.patch("install.run_claude", return_value=run("[]")):
            self.assertEqual(install.claude_json("claude", "plugin", "list"), [])


class Main(unittest.TestCase):
    """Runs main() against a temp settings folder with the claude CLI faked."""

    def run_main(
        self,
        argv,
        *,
        known=("axiom",),
        installed=(),
        installed_scope="user",
        install_rc=0,
        existing=None,
        rc_for=None,
        lists_fail=False,
        tty=False,
        on_run=None,
        legacy_in_home=False,
    ):
        """Run main() with the CLI faked. Sets ``self.json_calls`` and ``self.home_legacy`` too."""
        calls: list[tuple[str, ...]] = []
        self.json_calls: list[tuple[str, ...]] = []

        def fake_run(claude, *args, timeout=180):
            calls.append(args)
            if on_run:
                on_run(args, cfg)
            rc = rc_for(args) if rc_for else (install_rc if args[:2] == ("plugin", "install") else 0)
            return mock.Mock(returncode=rc, stdout="", stderr="boom\n")

        def fake_json(claude, *args):
            self.json_calls.append(args)
            if lists_fail:
                return None
            if args[:3] == ("plugin", "marketplace", "list"):
                return [{"name": n} for n in known]
            return [{"id": i, "scope": installed_scope} for i in installed]

        with tempfile.TemporaryDirectory() as d:
            home = Path(d) / "home"
            cfg = Path(d) / "cfg"
            home.mkdir()
            cfg.mkdir()
            if legacy_in_home:
                (home / ".claude" / "skills" / "ux-flow").mkdir(parents=True)
                (home / ".claude" / "skills" / "ux-flow" / "SKILL.md").write_text("x", encoding="utf-8")
            if existing is not None:
                (cfg / "settings.json").write_text(json.dumps(existing), encoding="utf-8")
            out = io.StringIO()
            with contextlib.ExitStack() as stack:
                stack.enter_context(mock.patch.dict("os.environ", {"CLAUDE_CONFIG_DIR": str(cfg)}))
                stack.enter_context(mock.patch.object(Path, "home", return_value=home))
                stack.enter_context(mock.patch("install.shutil.which", return_value="claude"))
                stack.enter_context(mock.patch("install.run_claude", fake_run))
                stack.enter_context(mock.patch("install.claude_json", fake_json))
                stack.enter_context(mock.patch("sys.stdin.isatty", return_value=tty))
                stack.enter_context(contextlib.redirect_stdout(out))
                code = install.main(argv)
            settings = (cfg / "settings.json")
            try:
                data = json.loads(settings.read_text(encoding="utf-8")) if settings.exists() else None
            except json.JSONDecodeError:
                data = "unparseable"  # a test that corrupts the file on purpose
            backups = sorted(p.name for p in cfg.glob("settings.json.bak-*"))
            self.home_legacy = (home / ".claude" / "skills" / "ux-flow").exists()
        return code, out.getvalue(), calls, data, backups

    def test_full_run_installs_every_plugin_and_writes_settings(self):
        code, out, calls, data, _ = self.run_main(["--yes", "--skip-vault"])
        self.assertEqual(code, 0)
        installs = [c[2] for c in calls if c[:2] == ("plugin", "install")]
        _, ids = install.read_marketplace(install.MARKETPLACE_JSON)
        self.assertEqual(installs, ids + [install.OFFICIAL_DATABRICKS])
        self.assertTrue(all(data["enabledPlugins"][i] for i in ids))
        self.assertNotIn("feed", out.lower())

    def test_dry_run_changes_nothing(self):
        code, out, calls, data, backups = self.run_main(["--dry-run", "--yes", "--skip-vault"], known=())
        self.assertEqual(code, 0)
        self.assertIsNone(data)
        self.assertEqual(backups, [])
        self.assertFalse([c for c in calls if c[:2] in (("plugin", "install"), ("plugin", "marketplace"))])
        self.assertIn("[DRY] would run: claude plugin marketplace add", out)

    def test_installed_plugins_are_not_installed_again(self):
        _, ids = install.read_marketplace(install.MARKETPLACE_JSON)
        code, out, calls, _, _ = self.run_main(["--yes", "--skip-vault"], installed=ids + [install.OFFICIAL_DATABRICKS])
        self.assertEqual(code, 0)
        self.assertFalse([c for c in calls if c[:2] == ("plugin", "install")])
        self.assertIn("already installed", out)

    def test_a_failed_install_is_reported_and_exits_1(self):
        code, out, _, _, _ = self.run_main(["--yes", "--skip-vault"], install_rc=1)
        self.assertEqual(code, 1)
        self.assertIn("could not install", out)
        self.assertIn("failure(s)", out)

    def test_the_official_marketplace_is_added_when_unknown(self):
        _, _, calls, _, _ = self.run_main(["--yes", "--skip-vault"], known=("axiom",))
        self.assertIn(("plugin", "marketplace", "add", install.OFFICIAL_MARKETPLACE_SOURCE), calls)

    def test_the_official_marketplace_is_not_added_when_known(self):
        _, _, calls, _, _ = self.run_main(["--yes", "--skip-vault"], known=("axiom", install.OFFICIAL_MARKETPLACE))
        self.assertNotIn(("plugin", "marketplace", "add", install.OFFICIAL_MARKETPLACE_SOURCE), calls)

    def test_a_failed_official_install_is_a_note_not_a_failure(self):
        def rc_for(args):
            return 1 if args[:3] == ("plugin", "install", install.OFFICIAL_DATABRICKS) else 0

        code, out, _, _, _ = self.run_main(["--yes", "--skip-vault"], rc_for=rc_for)
        self.assertEqual(code, 0)
        self.assertIn("[WARN] could not install " + install.OFFICIAL_DATABRICKS, out)
        self.assertIn("official databricks plugin not installed", out)
        self.assertNotIn("failure(s)", out)

    def test_a_failed_official_marketplace_add_skips_that_plugin(self):
        def rc_for(args):
            return 1 if args[:3] == ("plugin", "marketplace", "add") and args[3] == install.OFFICIAL_MARKETPLACE_SOURCE else 0

        code, out, calls, _, _ = self.run_main(["--yes", "--skip-vault"], rc_for=rc_for)
        self.assertEqual(code, 0)
        self.assertNotIn(("plugin", "install", install.OFFICIAL_DATABRICKS, "--scope", "user"), calls)
        self.assertIn("skipping the Databricks plugin", out)

    def test_the_old_skip_feed_check_flag_is_still_accepted(self):
        code, out, _, _, _ = self.run_main(["--yes", "--skip-vault", "--skip-feed-check"])
        self.assertEqual(code, 0)
        self.assertNotIn("feed", out.lower())

    def test_existing_settings_are_backed_up_and_kept(self):
        code, _, _, data, backups = self.run_main(["--yes", "--skip-vault"], existing={"model": "x"})
        self.assertEqual(code, 0)
        self.assertEqual(data["model"], "x")
        self.assertEqual(len(backups), 1)

    def test_unreadable_settings_stop_the_run_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d)
            (cfg / "settings.json").write_text("{broken", encoding="utf-8")
            out = io.StringIO()
            with contextlib.ExitStack() as stack:
                stack.enter_context(mock.patch.dict("os.environ", {"CLAUDE_CONFIG_DIR": str(cfg)}))
                stack.enter_context(mock.patch("install.shutil.which", return_value="claude"))
                stack.enter_context(contextlib.redirect_stdout(out))
                code = install.main(["--yes"])
            self.assertEqual(code, 2)
            self.assertEqual((cfg / "settings.json").read_text(encoding="utf-8"), "{broken")
            self.assertEqual(list(cfg.glob("*.bak-*")), [])

    def test_no_claude_on_path_stops_the_run(self):
        out = io.StringIO()
        with mock.patch("install.shutil.which", return_value=None), contextlib.redirect_stdout(out):
            self.assertEqual(install.main(["--yes"]), 2)
        self.assertIn("not on PATH", out.getvalue())

    def test_the_installer_never_asks_for_a_vault(self):
        with mock.patch("builtins.input", side_effect=AssertionError("asked for a vault")):
            code, out, _, data, _ = self.run_main([], tty=True, installed=self.all_ids())
        self.assertEqual(code, 0)
        self.assertNotIn("env", data)

    def test_an_existing_vault_setting_is_kept_and_described(self):
        with tempfile.TemporaryDirectory() as d:
            v2, legacy, plain = Path(d) / "v2", Path(d) / "legacy", Path(d) / "plain"
            (v2 / "_meta").mkdir(parents=True)
            (v2 / "_meta" / "vault.json").write_text("{}", encoding="utf-8")
            (legacy / "Designs").mkdir(parents=True)
            plain.mkdir()
            cases = [
                (v2, "keeping it as your default"),
                (legacy, "a legacy vault; keeping it. A repo that names a schema v2 vault will not use it"),
                (plain, "[WARN] DESIGN_DOCS_VAULT is set to"),
                (Path(d) / "missing", "which is not a folder on this machine"),
            ]
            for folder, message in cases:
                with self.subTest(folder=folder.name):
                    existing = {"env": {"DESIGN_DOCS_VAULT": str(folder)}}
                    code, out, _, data, _ = self.run_main(["--yes"], existing=existing)
                    self.assertEqual(code, 0)
                    self.assertEqual(data["env"]["DESIGN_DOCS_VAULT"], str(folder))  # never changed for them
                    self.assertIn(message, out)

    def all_ids(self):
        _, ids = install.read_marketplace(install.MARKETPLACE_JSON)
        return ids + [install.OFFICIAL_DATABRICKS]

    def test_an_explicit_vault_is_written(self):
        with tempfile.TemporaryDirectory() as v:
            (Path(v) / "Designs").mkdir()
            code, _, _, data, _ = self.run_main(["--yes", "--vault", v])
        self.assertEqual(code, 0)
        self.assertEqual(data["env"]["DESIGN_DOCS_VAULT"], str(Path(v).resolve()))

    def test_a_relative_vault_is_saved_as_an_absolute_path(self):
        with tempfile.TemporaryDirectory() as base:
            (Path(base) / "OneDrive" / "Vault" / "Designs").mkdir(parents=True)
            before = os.getcwd()
            os.chdir(base)
            try:
                code, _, _, data, _ = self.run_main(["--yes", "--vault", "OneDrive/Vault"])
            finally:
                os.chdir(before)
            saved = data["env"]["DESIGN_DOCS_VAULT"]
            self.assertEqual(code, 0)
            self.assertTrue(os.path.isabs(saved))
            self.assertEqual(Path(saved), (Path(base) / "OneDrive" / "Vault").resolve())

    # --- review of PR 128110 ---

    def test_old_skill_copies_are_looked_for_in_the_config_folder_not_the_real_home(self):
        # A copy in the real ~/.claude/skills must be left alone when CLAUDE_CONFIG_DIR points elsewhere.
        code, out, _, _, _ = self.run_main(["--yes", "--skip-vault"], legacy_in_home=True)
        self.assertEqual(code, 0)
        self.assertNotIn("old copy", out)
        self.assertTrue(self.home_legacy)

    def test_a_removal_that_fails_is_a_note_and_the_summary_still_prints(self):
        def seed(args, cfg):
            skills = cfg / "skills" / "ux-flow"
            skills.mkdir(parents=True, exist_ok=True)
            (skills / "SKILL.md").write_text("x", encoding="utf-8")

        with mock.patch("install.remove_folder", side_effect=PermissionError("locked")), mock.patch(
            "install.ask", return_value=True
        ):
            code, out, _, _, _ = self.run_main(["--skip-vault"], on_run=seed)
        self.assertEqual(code, 0)
        self.assertIn("could not remove", out)
        self.assertIn("could not be removed", out)
        self.assertIn("Done.", out)
        self.assertIn("Remove everything:", out)

    def test_a_timed_out_install_is_a_failed_install_and_the_summary_still_prints(self):
        timed_out = lambda args: 124 if args[:2] == ("plugin", "install") else 0  # noqa: E731
        code, out, _, _, _ = self.run_main(["--yes", "--skip-vault"], rc_for=timed_out)
        self.assertEqual(code, 1)
        self.assertIn("Finished with", out)
        self.assertIn("Remove everything:", out)

    def test_unreadable_lists_do_not_make_a_rerun_fail(self):
        # claude cannot list: add and install are still tried, and "already ..." is not a failure.
        with mock.patch("install.run_claude") as run:
            run.return_value = mock.Mock(returncode=1, stdout="", stderr="already installed")
            with mock.patch("install.claude_json", return_value=None), mock.patch(
                "install.shutil.which", return_value="claude"
            ), mock.patch("sys.stdin.isatty", return_value=False):
                with tempfile.TemporaryDirectory() as d, mock.patch.dict("os.environ", {"CLAUDE_CONFIG_DIR": d}):
                    out = io.StringIO()
                    with contextlib.redirect_stdout(out):
                        code = install.main(["--yes", "--skip-vault"])
        self.assertEqual(code, 0)
        self.assertIn("could not read the marketplace list", out.getvalue())
        self.assertIn("could not read the plugin list", out.getvalue())
        self.assertNotIn("[ERROR]", out.getvalue())

    def test_a_plugin_installed_at_another_scope_is_not_installed_again(self):
        _, ids = install.read_marketplace(install.MARKETPLACE_JSON)
        code, out, calls, _, _ = self.run_main(
            ["--yes", "--skip-vault"], installed=ids + [install.OFFICIAL_DATABRICKS], installed_scope="project"
        )
        self.assertEqual(code, 0)
        self.assertFalse([c for c in calls if c[:2] == ("plugin", "install")])
        self.assertIn("(project scope)", out)

    def test_dry_run_never_prompts(self):
        with mock.patch("builtins.input", side_effect=AssertionError("prompted during --dry-run")):
            code, out, _, _, _ = self.run_main(["--dry-run"], tty=True, known=())
        self.assertEqual(code, 0)
        self.assertNotIn("vault", out.lower())
        self.assertIn("[DRY] would run: claude plugin install databricks@", out)

    def test_the_marketplace_list_is_read_once(self):
        self.run_main(["--yes", "--skip-vault"], known=("axiom",))
        lists = [c for c in self.json_calls if c[:3] == ("plugin", "marketplace", "list")]
        self.assertEqual(len(lists), 1)

    def test_a_wrongly_shaped_settings_file_stops_before_the_marketplace_is_added(self):
        code, out, calls, data, backups = self.run_main(["--yes"], known=(), existing={"enabledPlugins": []})
        self.assertEqual(code, 2)
        self.assertIn("Nothing was changed", out)
        self.assertEqual(calls, [])
        self.assertEqual(backups, [])

    def test_settings_that_break_after_the_marketplace_add_are_not_reported_as_unchanged(self):
        def corrupt(args, cfg):
            if args[:3] == ("plugin", "marketplace", "add"):
                (cfg / "settings.json").write_text("{broken", encoding="utf-8")

        code, out, _, _, _ = self.run_main(["--yes", "--skip-vault"], known=(), on_run=corrupt)
        self.assertEqual(code, 1)
        self.assertIn("The marketplace was added", out)
        self.assertNotIn("Nothing was changed", out)


if __name__ == "__main__":
    unittest.main(verbosity=1)
