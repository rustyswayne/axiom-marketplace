# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Tests for the vault kit in axiom-design: vault.py and find_vault.py (stdlib only).

    uv run scripts/test_vault.py
"""

from __future__ import annotations

import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN = REPO_ROOT / "plugins" / "axiom-design"
sys.path.insert(0, str(PLUGIN / "scripts"))

import find_vault  # noqa: E402
import vault  # noqa: E402

ASSETS = PLUGIN / "assets" / "vault"
SSH_HOST = vault.ssh_host  # the tests of a project vault replace it


def run(*argv: str) -> tuple[int, str, str]:
    """Run vault.py's main() and return (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = vault.main([str(a) for a in argv])
    return code, out.getvalue(), err.getvalue()


def note(root: Path, rel: str, frontmatter: str, body: str = "Body.\n") -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\n{frontmatter.strip()}\n---\n\n{body}", encoding="utf-8", newline="\n")  # LF on Windows too
    return path


class TempVault(unittest.TestCase):
    """A fresh vault made by ``init`` in a temp folder."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "demo_vault"
        code, self.init_out, err = run(self.root, "init", "--areas", "vault,skills")
        self.assertEqual(code, 0, err)

    def lint(self) -> tuple[int, list[str]]:
        code, out, _ = run(self.root, "lint")
        return code, out.splitlines()

    def design(self, slug: str = "big-thing", status: str = "draft") -> None:
        note(
            self.root,
            f"50-designs/{slug}/{slug}.md",
            f"type: design\nstatus: {status}\nsummary: A design.\ncreated: 2026-12-02\ntags: [area/vault]",
        )


class Parser(unittest.TestCase):
    def parse(self, frontmatter: str) -> dict:
        return vault.parse_frontmatter(f"---\n{frontmatter}\n---\n\nbody")[0]

    def test_an_inline_comment_is_not_part_of_the_value(self):
        fm = self.parse("kind: functional        # functional | non-functional\nquality:   # only for NFRs: a | b\n")
        self.assertEqual(fm["kind"], "functional")
        self.assertEqual(fm["quality"], [])
        self.assertNotIn("_yaml_errors", fm)

    def test_a_list_with_a_comment_and_a_list_item_with_a_comment(self):
        fm = self.parse("aliases: []   # accepted synonyms\navoid: [a, b]  # words\ntags:\n  - area/x  # why\n")
        self.assertEqual(fm["aliases"], [])
        self.assertEqual(fm["avoid"], ["a", "b"])
        self.assertEqual(fm["tags"], ["area/x"])

    def test_a_hash_inside_quotes_or_a_link_is_kept(self):
        fm = self.parse('owner: "[[stakeholders#Alex]]"\nsummary: "Fix #12 # really"\nref: C#\n')
        self.assertEqual(fm["owner"], "[[stakeholders#Alex]]")
        self.assertEqual(fm["summary"], "Fix #12 # really")
        self.assertEqual(fm["ref"], "C#")

    def test_an_unquoted_colon_is_still_an_error(self):
        self.assertIn("_yaml_errors", self.parse("summary: Stage 3: the content\n"))

    def test_whole_word_match_copes_with_a_symbol_at_the_edge(self):
        pattern = vault.word_pattern("stage (ux flow)")
        self.assertTrue(pattern.search("We ran Stage (UX flow) twice."))
        self.assertFalse(vault.word_pattern("wave").search("a microwave"))


class NumberedHomes(unittest.TestCase):
    """ADR-022: capabilities and changes have numbered folders; the kind folders are gone."""

    def test_no_type_names_a_kind_folder(self):
        folders = {spec["folder"] for spec in vault.SCHEMA["types"].values()}
        self.assertFalse({f.split("/")[0] for f in folders} & {"1-product", "2-work", "3-record"}, folders)
        self.assertEqual(vault.TYPE_FOLDER["capability"], "45-capabilities")
        self.assertEqual({vault.TYPE_FOLDER[t] for t in ("change", "task", "release")}, {"55-changes"})

    def test_only_the_move_names_the_old_folders(self):
        """A skill, template, or view that names an old folder sends notes to a place no vault has."""
        allowed = {"skills/vault-update/SKILL.md", "assets/vault/managed/_meta/schema.md", "assets/vault/managed/_meta/schema.json"}
        plugins = PLUGIN.parent
        found = []
        for path in sorted(plugins.rglob("*")):
            rel = path.relative_to(PLUGIN).as_posix() if path.is_relative_to(PLUGIN) else ""
            if not path.is_file() or "/evals/" in path.as_posix() or path.suffix not in {".md", ".json", ".base", ".py"} or rel in allowed:
                continue
            if path.name in {"vault.py", "CHANGELOG.md"}:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            found += [f"{path.relative_to(plugins)}: {w}" for w in ("1-product/", "2-work/", "3-record/") if w in text]
        self.assertEqual(found, [])


class DecisionsStayInTheVault(unittest.TestCase):
    """ADR-024: no plugin file tells a project to keep copies of decisions in its repo."""

    def test_no_plugin_file_names_a_repo_copy_of_decisions(self):
        found = [
            str(path.relative_to(PLUGIN.parent))
            for path in sorted(PLUGIN.parent.rglob("*"))
            if path.is_file() and "/evals/results/" not in path.as_posix() and path.name != "CHANGELOG.md"
            and path.suffix in {".md", ".py", ".json", ".yaml"} and "docs/adrs" in path.read_text(encoding="utf-8", errors="replace")
        ]
        self.assertEqual(found, [])

    def test_no_plugin_line_says_decisions_are_copied_to_the_repo(self):
        # The rule, not one path: a line that names decisions, a copy, and the repo or docs/.
        said = re.compile(r"(?=.*\b(ADRs?|decisions?)\b)(?=.*\bcop(y|ied|ies|ying)\b)(?=.*(\brepo\b|docs/))", re.IGNORECASE)
        allowed = re.compile(r"\b(nothing|not|never|no)\b[^.]*\bcop", re.IGNORECASE)
        found = [
            f"{path.relative_to(PLUGIN.parent)}:{number}"
            for path in sorted(PLUGIN.parent.rglob("*.md"))
            if "/evals/" not in path.as_posix() and path.name != "CHANGELOG.md"
            for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1)
            if said.search(line) and not allowed.search(line)
        ]
        self.assertEqual(found, [])


class EscapedPipe(TempVault):
    """Obsidian writes a link inside a table as ``[[note\\|alias]]``; the backslash is not part of the name."""

    def test_a_link_with_an_escaped_pipe_resolves_and_a_missing_one_is_named_plainly(self):
        self.design()
        note(self.root, "50-designs/big-thing/big-thing.notes.md",
             'type: part\nstatus: draft\nsummary: Notes.\nparent: "[[big-thing]]"\ncreated: 2026-12-02\ntags: [area/vault]',
             "| Note | Why |\n|---|---|\n| [[big-thing\\|the hub]] | parent |\n| [[missing-note\\|gone]] | none |\n\nA stray backslash: [[big-thing\\]].\n")
        found = [line for line in self.lint()[1] if "body link" in line]
        self.assertEqual(found, ["WARN  50-designs/big-thing/big-thing.notes.md: body link [[missing-note]] not found",
                                 "WARN  50-designs/big-thing/big-thing.notes.md: body link [[big-thing\\]] not found"])


class Init(TempVault):
    def test_a_new_vault_has_every_folder_and_lints_clean(self):
        for folder in vault.FOLDERS + ["20-lexicon/universal", "_meta/templates", "_meta/scripts", ".obsidian"]:
            self.assertTrue((self.root / folder).is_dir(), folder)
        for file in ("CLAUDE.md", "README.md", "home.md", "90-views/designs.base", ".obsidian/templates.json"):
            self.assertTrue((self.root / file).is_file(), file)
        code, lines = self.lint()
        self.assertEqual(code, 0)
        self.assertRegex(lines[-1], r"^\d+ notes, 0 errors, 0 warnings$")

    def test_every_universal_term_arrives_accepted(self):
        terms = sorted((self.root / "20-lexicon" / "universal").glob("*.md"))
        self.assertTrue(terms)
        for term in terms:
            props = vault.parse_frontmatter(term.read_text(encoding="utf-8"))[0]
            self.assertEqual(props["status"], "accepted", term.name)

    def test_vault_json_is_stamped(self):
        config = json.loads((self.root / "_meta" / "vault.json").read_text(encoding="utf-8"))
        self.assertEqual(config["schemaVersion"], vault.SCHEMA_VERSION)
        self.assertEqual(config["project"], "demo_vault")
        self.assertIs(config["allowSelfApproval"], False)
        self.assertEqual(config["areas"], ["skills", "vault"])
        self.assertEqual(config["managed"]["plugin"], "axiom-design")
        files = config["managed"]["files"]
        self.assertIn("_meta/schema.md", files)
        self.assertIn("_meta/scripts/vault.py", files)
        self.assertIn("20-lexicon/universal/hub.md", files)
        self.assertNotIn("home.md", files)  # seeded, not managed
        self.assertTrue(config["lexicons"]["universal"].startswith("axiom-design@"))

    def test_the_vault_copy_of_the_script_is_this_script(self):
        self.assertEqual(
            vault.file_hash((self.root / "_meta/scripts/vault.py").read_bytes()),
            vault.file_hash((PLUGIN / "scripts" / "vault.py").read_bytes()),
        )

    def test_init_refuses_an_existing_vault_and_keeps_files_already_there(self):
        code, _, err = run(self.root, "init")
        self.assertEqual(code, 2)
        self.assertIn("already a vault", err)
        other = self.root.parent / "second"
        other.mkdir()
        (other / "README.md").write_text("mine\n", encoding="utf-8")
        code, out, _ = run(other, "init")
        self.assertEqual(code, 0)
        self.assertEqual((other / "README.md").read_text(encoding="utf-8"), "mine\n")
        self.assertIn("kept    README.md", out)

    def test_init_never_overwrites_a_file_where_the_kit_goes(self):
        folder = self.root.parent / "has_files"
        mine = folder / "_meta" / "templates" / "design.md"
        mine.parent.mkdir(parents=True)
        mine.write_text("my own template\n", encoding="utf-8")
        code, out, err = run(folder, "init")
        self.assertEqual(code, 2)
        self.assertIn("already has files where the vault kit goes (_meta/templates/design.md)", err)
        self.assertIn("Nothing was changed", err)
        self.assertEqual(mine.read_text(encoding="utf-8"), "my own template\n")
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["_meta"])  # no folders, no vault.json

    def test_comma_lists_ignore_spaces_and_empty_items(self):
        folder = self.root.parent / "spaced"
        self.assertEqual(run(folder, "init", "--areas", "ui, data,")[0], 0)
        config = json.loads((folder / "_meta" / "vault.json").read_text(encoding="utf-8"))
        self.assertEqual(config["areas"], ["data", "ui"])
        out = run(folder, "index", "--type", " term , design,")[1]
        self.assertIn("hub | term", out)

    def test_every_template_makes_a_note_that_lints(self):
        folders = dict(vault.TYPE_FOLDER)
        for template in sorted((self.root / "_meta" / "templates").glob("*.md")):
            text = template.read_text(encoding="utf-8").replace("{{title}}", "sample").replace("{{date}}", "2026-12-02")
            text = text.replace("summary: \n", "summary: A sample note.\n").replace("[[design-slug]]", "[[sample-design]]")
            text = text.replace("[[change-slug]]", "[[sample-change]]")
            kind = vault.parse_frontmatter(text)[0]["type"]
            folder = folders[kind] + ("/sample-design" if kind in {"part", "log"} else "/sample-capability" if kind == "capability" else "")
            name = {"part": f"sample-design.{template.stem}", "log": "sample-design.log"}.get(kind, f"sample-{template.stem}")
            if template.stem == "design":
                folder, name = folders[kind] + "/sample-design", "sample-design"
            if kind in {"change", "epic"}:
                folder, name = folders[kind] + f"/sample-{kind}", f"sample-{kind}"
            if kind == "task":
                folder, name = folders[kind] + "/sample-change/tasks", "sample-change.t1-sample"
            path = self.root / folder / f"{name}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        code, lines = self.lint()
        errors = [line for line in lines if line.startswith("ERROR")]
        self.assertEqual(errors, [])
        self.assertEqual(code, 0)

    def test_every_template_passes_the_format_check(self):
        # A template's fault reaches every note made from it. The first was a table Obsidian would not draw.
        checker = PLUGIN / "scripts" / "check_md_format.py"
        templates = sorted((ASSETS / "managed" / "_meta" / "templates").glob("*.md"))
        result = subprocess.run([sys.executable, str(checker), *map(str, templates)], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        broken = self.root / "broken.md"
        broken.write_text("# A\n\n## Options considered\n| a | b |\n|---|---|\n", encoding="utf-8")
        result = subprocess.run([sys.executable, str(checker), str(broken)], capture_output=True, text=True, check=False)
        self.assertNotEqual(result.returncode, 0, "the check must catch a table with no empty line above it")

    def test_templates_exist_for_every_note_type(self):
        types = set()
        for template in (ASSETS / "managed" / "_meta" / "templates").glob("*.md"):
            types.add(vault.parse_frontmatter(template.read_text(encoding="utf-8"))[0]["type"])
        self.assertEqual(types, set(vault.TYPE_FOLDER))


class Views(TempVault):
    def test_every_view_leaves_out_the_templates(self):
        views = sorted((self.root / "90-views").glob("*.base"))
        self.assertTrue(views)
        for view in views:
            self.assertIn('file.folder != "_meta/templates"', view.read_text(encoding="utf-8"), view.name)

    def test_the_inbox_view_lists_inbox_notes_and_home_shows_it(self):
        text = (self.root / "90-views" / "inbox.base").read_text(encoding="utf-8")
        self.assertIn('type == "inbox"', text)
        self.assertIn("![[inbox.base#Waiting]]", (self.root / "home.md").read_text(encoding="utf-8"))


class ManagedViews(TempVault):
    def views(self) -> list[str]:
        return sorted(p.name for p in (ASSETS / "managed" / "90-views").glob("*.base"))

    def read(self, rel: str) -> str:
        return (self.root / rel).read_text(encoding="utf-8")

    def test_the_views_are_managed_and_none_is_seeded(self):
        self.assertFalse((ASSETS / "seed" / "90-views").exists())
        managed = json.loads(self.read("_meta/vault.json"))["managed"]["files"]
        self.assertTrue(self.views())
        for name in self.views():
            self.assertIn(f"90-views/{name}", managed)

    def test_the_schema_lists_exactly_the_managed_views(self):
        schema = (ASSETS / "managed" / "_meta" / "schema.md").read_text(encoding="utf-8")
        line = next(ln for ln in schema.splitlines() if ln.startswith("**Managed views.**"))
        listed_part = line.split("managed:")[1].split(". A change")[0]
        listed = sorted(f"{name}.base" for name in re.findall(r"`([a-z-]+)`", listed_part))
        self.assertEqual(listed, self.views())

    def test_no_view_wraps_a_value_in_single_quotes(self):
        # Obsidian saves a .base file without them, and lint then calls the view edited by hand (#1159861).
        quoted = re.compile(r"^\s*(?:-\s*)?[^\s#:][^:]*:\s*'.*'\s*$")
        found = [
            f"{name}:{i}: {line.strip()}"
            for name in self.views()
            for i, line in enumerate((ASSETS / "managed" / "90-views" / name).read_text(encoding="utf-8").splitlines(), 1)
            if quoted.match(line)
        ]
        self.assertEqual(found, [])

    def test_a_hand_edited_view_is_flagged_then_overwritten_by_update(self):
        view = self.root / "90-views" / "designs.base"
        original = view.read_bytes()
        view.write_text("my own filter", encoding="utf-8")
        self.assertIn("90-views/designs.base: managed file was edited by hand", " ".join(self.lint()[1]))
        out = run(self.root, "update", "--dry-run")[1]
        self.assertIn("[DRY] would update  90-views/designs.base", out)
        self.assertEqual(view.read_text(encoding="utf-8"), "my own filter")
        run(self.root, "update")
        self.assertEqual(view.read_bytes(), original)

    def test_a_view_of_your_own_is_never_touched(self):
        mine = self.root / "90-views" / "my-board.base"
        mine.write_text("filters: mine", encoding="utf-8")
        out = run(self.root, "update")[1]
        self.assertEqual(mine.read_text(encoding="utf-8"), "filters: mine")
        self.assertNotIn("my-board", out)
        self.assertRegex(self.lint()[1][-1], r"0 errors, 0 warnings$")

    def test_a_vault_from_before_the_views_were_managed_takes_them_on_update(self):
        path = self.root / "_meta" / "vault.json"
        config = json.loads(path.read_text(encoding="utf-8"))
        config["schemaVersion"] = "2.1.0"
        files = config["managed"]["files"]
        config["managed"]["files"] = {k: v for k, v in files.items() if not k.startswith("90-views/")}
        path.write_text(json.dumps(config), encoding="utf-8")
        (self.root / "90-views" / "designs.base").write_text("old copy", encoding="utf-8")
        out = run(self.root, "update")[1]
        self.assertIn("update  90-views/designs.base", out)
        self.assertIn(f"schema {vault.SCHEMA_VERSION}", out)
        self.assertRegex(self.lint()[1][-1], r"0 errors, 0 warnings$")


class Inbox(TempVault):
    def capture(self, slug: str = "cache-idea") -> None:
        body = f"# {slug}\n\nRaw words.\n"
        note(self.root, f"00-inbox/{slug}.md", "type: inbox\ncreated: 2026-12-02", body)

    def test_an_inbox_note_needs_no_status_or_summary_and_lints_clean(self):
        self.capture()
        code, lines = self.lint()
        self.assertEqual(code, 0)
        self.assertRegex(lines[-1], r"0 errors, 0 warnings$")

    def test_the_index_lists_what_is_waiting(self):
        self.capture("cache-idea")
        self.capture("export-question")
        self.design("big-thing")
        out = run(self.root, "index", "--type", "inbox")[1]
        self.assertIn("cache-idea | inbox", out)
        self.assertIn("export-question | inbox", out)
        self.assertNotIn("big-thing", out)

    def test_the_inbox_template_makes_a_note_the_index_finds(self):
        template = (self.root / "_meta" / "templates" / "inbox.md").read_text(encoding="utf-8")
        path = self.root / "00-inbox" / "from-template.md"
        path.write_text(template.replace("{{title}}", "from-template").replace("{{date}}", "2026-12-02"), encoding="utf-8")
        self.assertIn("from-template | inbox", run(self.root, "index", "--type", "inbox")[1])
        self.assertRegex(self.lint()[1][-1], r"0 errors, 0 warnings$")


class Update(TempVault):
    def test_a_fresh_vault_needs_no_update(self):
        code, out, _ = run(self.root, "update", "--dry-run")
        self.assertEqual((code, out.strip()), (0, "Nothing to update."))

    def test_an_edited_managed_file_is_warned_about_and_restored(self):
        schema = self.root / "_meta" / "schema.md"
        original = schema.read_bytes()
        schema.write_text("mine\n", encoding="utf-8")
        _, lines = self.lint()
        self.assertTrue(any("_meta/schema.md: managed file was edited by hand" in line for line in lines))

        code, out, _ = run(self.root, "update", "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("[DRY] would update  _meta/schema.md", out)
        self.assertEqual(schema.read_text(encoding="utf-8"), "mine\n")

        code, out, _ = run(self.root, "update")
        self.assertEqual(code, 0)
        self.assertEqual(schema.read_bytes(), original)
        self.assertRegex(self.lint()[1][-1], r"0 errors, 0 warnings$")

    def test_line_endings_alone_are_not_an_edit(self):
        schema = self.root / "_meta" / "schema.md"
        schema.write_bytes(schema.read_bytes().replace(b"\n", b"\r\n"))
        self.assertRegex(self.lint()[1][-1], r"0 errors, 0 warnings$")
        self.assertEqual(run(self.root, "update", "--dry-run")[1].strip(), "Nothing to update.")

    def test_project_notes_and_edited_seed_files_are_kept_and_a_missing_seed_is_added(self):
        self.design()
        mine = self.root / "50-designs" / "big-thing" / "big-thing.md"
        before = mine.read_bytes()
        (self.root / "home.md").write_text("my home\n", encoding="utf-8")
        (self.root / "90-views" / "risks.base").unlink()
        (self.root / "_meta" / "templates" / "term.md").unlink()

        code, out, _ = run(self.root, "update")
        self.assertEqual(code, 0)
        self.assertEqual(mine.read_bytes(), before)
        self.assertEqual((self.root / "home.md").read_text(encoding="utf-8"), "my home\n")
        self.assertTrue((self.root / "90-views" / "risks.base").is_file())
        self.assertTrue((self.root / "_meta" / "templates" / "term.md").is_file())
        self.assertIn("add     90-views/risks.base", out)
        self.assertNotIn("seed file", out.split("90-views/risks.base")[1].splitlines()[0])
        self.assertNotIn("home.md", out)

    def test_update_keeps_the_projects_own_settings(self):
        path = self.root / "_meta" / "vault.json"
        config = json.loads(path.read_text(encoding="utf-8"))
        config["repo"] = "https://example/repo"
        config["allowSelfApproval"] = True
        config["managed"]["version"] = "0.0.1"
        path.write_text(json.dumps(config), encoding="utf-8")
        code, out, _ = run(self.root, "update")
        self.assertEqual(code, 0)
        self.assertIn("_meta/vault.json", out)
        after = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(after["repo"], "https://example/repo")
        self.assertIs(after["allowSelfApproval"], True)
        self.assertEqual(after["areas"], ["skills", "vault"])
        self.assertNotEqual(after["managed"]["version"], "0.0.1")

    def test_update_adds_a_disabled_self_approval_setting_to_older_vaults(self):
        config = vault.read_vault_json(self.root)
        config.pop("allowSelfApproval")
        vault.save_vault_json(self.root, config)
        self.assertEqual(run(self.root, "update")[0], 0)
        self.assertIs(vault.read_vault_json(self.root)["allowSelfApproval"], False)

    def test_an_older_plugin_does_not_downgrade_a_newer_vault(self):
        path = self.root / "_meta" / "vault.json"
        schema = self.root / "_meta" / "schema.md"
        schema.write_text("the newer schema\n", encoding="utf-8")
        for change, message in (
            ({"schemaVersion": "2.99.0"}, "the vault is schema 2.99.0, which is newer than this plugin's"),
            ({"managed_version": "99.0.0"}, "came from axiom-design 99.0.0, which is newer than this copy"),
        ):
            with self.subTest(change=change):
                config = json.loads(path.read_text(encoding="utf-8"))
                config["schemaVersion"] = change.get("schemaVersion", vault.SCHEMA_VERSION)
                config["managed"]["version"] = change.get("managed_version", vault.plugin_version())
                path.write_text(json.dumps(config), encoding="utf-8")
                before = path.read_bytes()
                for argv in (["update"], ["update", "--dry-run"]):
                    code, out, err = run(self.root, *argv)
                    self.assertEqual(code, 2)
                    self.assertIn(message, err)
                    self.assertIn("would downgrade the vault", err)
                self.assertEqual(path.read_bytes(), before)
                self.assertEqual(schema.read_text(encoding="utf-8"), "the newer schema\n")

    def test_lint_tells_a_newer_vault_to_update_the_plugin_not_the_vault(self):
        path = self.root / "_meta" / "vault.json"
        config = json.loads(path.read_text(encoding="utf-8"))
        config["schemaVersion"] = "2.99.0"
        path.write_text(json.dumps(config), encoding="utf-8")
        text = run(self.root, "lint")[1]
        self.assertIn("schema 2.99.0 is newer than this vault.py", text)
        self.assertIn("update the axiom-design plugin", text)
        self.assertNotIn("; run vault-update", text)

    def test_update_refuses_a_folder_that_is_not_a_vault_or_is_another_major_version(self):
        plain = self.root.parent / "plain"
        plain.mkdir()
        self.assertEqual(run(plain, "update")[0], 2)
        path = self.root / "_meta" / "vault.json"
        config = json.loads(path.read_text(encoding="utf-8"))
        config["schemaVersion"] = "1.0.0"
        path.write_text(json.dumps(config), encoding="utf-8")
        code, _, err = run(self.root, "update")
        self.assertEqual(code, 2)
        self.assertIn("needs an upgrade", err)


class Index(TempVault):
    def test_closed_notes_are_hidden_unless_asked_for(self):
        self.design("live-one", "accepted")
        self.design("old-one", "done")
        self.design("gone-one", "dropped")
        default = run(self.root, "index", "--type", "design")[1]
        self.assertIn("live-one", default)
        self.assertNotIn("old-one", default)
        self.assertNotIn("gone-one", default)
        everything = run(self.root, "index", "--type", "design", "--all")[1]
        self.assertIn("old-one", everything)
        self.assertIn("gone-one", everything)
        self.assertIn("old-one", run(self.root, "index", "--status", "done")[1])

    def test_a_term_line_carries_aliases_and_avoid_words(self):
        out = run(self.root, "index", "--type", "term")[1]
        hub = next(line for line in out.splitlines() if line.startswith("hub |"))
        self.assertIn("| aliases: design hub", hub)
        self.assertIn("| avoid: umbrella, umbrella doc", hub)

    def test_brief_keeps_done_notes_but_not_dropped_ones(self):
        self.design("old-one", "done")
        self.design("gone-one", "dropped")
        out = run(self.root, "brief", "--type", "design")[1]
        self.assertIn("old-one", out)
        self.assertNotIn("gone-one", out)

    def test_brief_of_named_notes_gives_the_summary_and_the_tldr(self):
        self.design("gone-one", "dropped")
        note(
            self.root,
            "70-research/an-audit.md",
            "type: research\nstatus: draft\nsummary: An audit.",
            "# An audit\n\n## TL;DR\n- First point.\n- Second point.\n\n## Method\n- Not in the brief.\n",
        )
        code, out, _ = run(self.root, "brief", "--note", "an-audit,gone-one", "--level", "1")
        self.assertEqual(code, 0)
        self.assertIn("## an-audit (research, draft)\nAn audit.\n- First point.\n- Second point.\n", out)
        self.assertIn("## gone-one (design, dropped)", out)
        self.assertNotIn("Not in the brief", out)
        self.assertEqual(run(self.root, "brief", "--note", "nope")[0], 2)


class Impact(TempVault):
    def test_a_term_whose_name_ends_in_a_bracket_finds_its_uses(self):
        note(
            self.root,
            "70-research/an-audit.md",
            "type: research\nstatus: draft\nsummary: An audit.\ncreated: 2026-12-02",
            "Each stage (ux flow) has a gate.\n",
        )
        code, out, _ = run(self.root, "impact", "stage (ux flow)")
        self.assertEqual(code, 0)
        self.assertIn("term-use | an-audit", out)

    def test_typed_links_give_levels_and_an_unknown_note_is_an_error(self):
        self.design()
        note(
            self.root,
            "50-designs/big-thing/big-thing.one.md",
            'type: part\nstatus: draft\nsummary: A part.\nparent: "[[big-thing]]"\ncreated: 2026-12-02',
        )
        note(self.root, "50-designs/big-thing/big-thing.log.md", 'type: log\nparent: "[[big-thing]]"')
        out = run(self.root, "impact", "big-thing")[1]
        self.assertIn("1 link away | big-thing.one | part | draft | via parent:big-thing", out)
        self.assertNotRegex(out, r"(?m)^L\d")  # plain words, not a code that needs the schema
        self.assertNotIn("big-thing.log", out)  # a log is never sent back for review
        self.assertEqual(run(self.root, "impact", "nope")[0], 2)


class Stale(TempVault):
    """``stale``: one note that trips each check, and one that does not."""

    def stale(self, *extra: str) -> list[str]:
        code, out, _ = run(self.root, "stale", *extra)
        self.assertEqual(code, 0)
        return out.splitlines()

    def hits(self, check: str) -> list[str]:
        return [line.split(" | ")[0] for line in self.stale() if f"| {check} |" in line]

    def reason(self, name: str) -> str:
        return next(line for line in self.stale() if line.startswith(f"{name} |")).split(" | ")[4]

    def decision(self, name: str, status: str = "accepted", extra: str = "") -> None:
        note(self.root, f"60-decisions/{name}.md", f"type: decision\nstatus: {status}\nsummary: A choice.\ncreated: 2026-12-02\n{extra}")

    def req(self, name: str = "REQ-001-need") -> None:
        note(self.root, f"30-requirements/{name}.md", "type: requirement\nstatus: accepted\nsummary: A need.\ncreated: 2026-12-02")

    def hub(self, slug: str, status: str, extra: str = "") -> None:
        note(self.root, f"50-designs/{slug}/{slug}.md", f"type: design\nstatus: {status}\nsummary: A design.\ncreated: 2026-12-02\n{extra}")

    def part(self, slug: str, name: str, status: str) -> None:
        note(
            self.root,
            f"50-designs/{slug}/{slug}.{name}.md",
            f'type: part\nstatus: {status}\nsummary: A part.\nparent: "[[{slug}]]"\ncreated: 2026-12-02',
        )

    def test_a_fresh_vault_has_nothing_stale_and_nothing_is_changed(self):
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        lines = self.stale()
        self.assertEqual(lines[-1], "0 finding(s). Nothing was changed.")
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})

    def test_a_proposed_decision_that_done_work_follows(self):
        self.req()
        self.decision("ADR-001-used", "proposed")
        self.decision("ADR-002-pending", "proposed")
        self.hub("shipped", "done", 'implements: ["[[REQ-001-need]]"]\ndecided_by: ["[[ADR-001-used]]"]')
        self.hub("planned", "draft", 'implements: ["[[REQ-001-need]]"]\ndecided_by: ["[[ADR-002-pending]]"]')
        self.assertEqual(self.hits("agreed in practice"), ["ADR-001-used"])

    def test_a_design_whose_parts_are_all_closed(self):
        self.req()
        self.hub("ended", "accepted", 'implements: ["[[REQ-001-need]]"]')
        self.part("ended", "one", "done")
        self.part("ended", "two", "dropped")
        self.hub("going", "accepted", 'implements: ["[[REQ-001-need]]"]')
        self.part("going", "one", "done")
        self.part("going", "two", "accepted")
        self.assertEqual(self.hits("work ended"), ["ended"])
        self.assertIn("but all 2 parts are closed (likely done)", self.reason("ended"))

    def test_a_design_whose_parts_were_all_dropped_is_likely_dropped(self):
        self.req()
        self.hub("drop", "accepted", 'implements: ["[[REQ-001-need]]"]')
        self.part("drop", "one", "dropped")
        self.hub("shipped", "accepted", 'implements: ["[[REQ-001-need]]"]')
        self.part("shipped", "one", "done")
        self.part("shipped", "two", "done")
        self.assertIn("but its 1 part is dropped (likely dropped)", self.reason("drop"))
        self.assertIn("but all 2 parts are done (likely done)", self.reason("shipped"))

    def test_a_superseded_note_with_no_successor(self):
        self.decision("ADR-001-old", "superseded")
        self.decision("ADR-002-orphan", "superseded")
        self.decision("ADR-003-new", extra='supersedes: ["[[ADR-001-old]]"]')
        self.assertEqual(self.hits("no successor"), ["ADR-002-orphan"])

    def test_a_project_term_nobody_uses(self):
        for word in ("widget", "gadget"):
            note(self.root, f"20-lexicon/{word}.md", f"type: term\nstatus: accepted\nsummary: A {word}.\nscope: project\ncreated: 2026-12-02")
        note(self.root, "70-research/survey.md", "type: research\nstatus: draft\nsummary: A survey.\ncreated: 2026-12-02", "Each widget is counted.\n")
        self.assertEqual(self.hits("unused term"), ["gadget"])

    def test_a_note_nothing_links_to(self):
        note(self.root, "70-research/alone.md", "type: research\nstatus: draft\nsummary: Alone.\ncreated: 2026-12-02")
        note(self.root, "70-research/cited.md", "type: research\nstatus: draft\nsummary: Cited.\ncreated: 2026-12-02")
        note(self.root, "70-research/citer.md", "type: research\nstatus: draft\nsummary: Cites.\ncreated: 2026-12-02", "See [[cited]].\n")
        self.assertIn("alone", self.hits("no inbound link"))
        self.assertNotIn("cited", self.hits("no inbound link"))

    def test_a_design_that_implements_nothing(self):
        self.req()
        self.hub("loose", "draft")
        self.hub("tied", "draft", 'implements: ["[[REQ-001-need]]"]')
        self.hub("finished", "done")
        self.assertEqual(self.hits("no implements"), ["loose"])

    def test_a_decision_nothing_cites(self):
        self.req()
        self.decision("ADR-001-cited")
        self.decision("ADR-002-uncited")
        self.hub("work", "draft", 'implements: ["[[REQ-001-need]]"]\ndecided_by: ["[[ADR-001-cited]]"]')
        self.assertEqual(self.hits("uncited decision"), ["ADR-002-uncited"])

    def test_each_line_says_how_long_ago_the_note_was_edited(self):
        path = note(self.root, "70-research/old.md", "type: research\nstatus: draft\nsummary: Old.\ncreated: 2026-12-02")
        stamp = dt.datetime(2026, 11, 1, 12).timestamp()
        os.utime(path, (stamp, stamp))
        line = next(x for x in self.stale("--today", "2026-11-24") if x.startswith("old |"))
        self.assertTrue(line.endswith("| edited 23 days ago"), line)


class Capabilities(TempVault):
    """A capability and its parts: their folder, their statuses, and an owner once live."""

    CAP = "45-capabilities/validate"

    def capability(self, status: str = "draft", extra: str = "owner: Alex\ncoverage: partial") -> None:
        note(self.root, f"{self.CAP}/validate.md", f"type: capability\nstatus: {status}\nsummary: Checks the data.\ncreated: 2026-12-09\n{extra}")

    def cap_part(self, name: str, status: str, extra: str = "", folder: str | None = None) -> str:
        rel = f"{folder or self.CAP}/validate.{name}.md"
        note(self.root, rel, f'type: part\nstatus: {status}\nsummary: A part.\nparent: "[[validate]]"\ncreated: 2026-12-09\n{extra}')
        return rel

    def errors(self) -> list[str]:
        return [line for line in self.lint()[1] if line.startswith("ERROR")]

    def test_a_capability_with_live_parts_and_owners_lints_clean(self):
        self.capability("live")
        self.cap_part("rules", "live", "owner: Alex (architect, for product)")
        self.cap_part("build", "draft")
        code, lines = self.lint()
        self.assertEqual(code, 0, lines)
        self.assertRegex(lines[-1], r" 0 errors, 0 warnings$")

    def test_a_live_part_or_capability_needs_an_owner(self):
        self.capability("live", "owner:\ncoverage: full")
        rel = self.cap_part("rules", "live")
        self.cap_part("build", "draft")  # a draft needs no owner yet
        errors = self.errors()
        self.assertIn(f"ERROR {rel}: a live part needs 'owner'", errors)
        self.assertIn(f"ERROR {self.CAP}/validate.md: a live capability needs 'owner'", errors)
        self.assertEqual(len(errors), 2, errors)

    def test_a_part_takes_its_statuses_and_folder_from_its_parent(self):
        self.capability()
        accepted = self.cap_part("rules", "accepted")
        self.design("big-thing", "accepted")
        live = "50-designs/big-thing/big-thing.one.md"
        note(self.root, live, 'type: part\nstatus: live\nsummary: A part.\nparent: "[[big-thing]]"\ncreated: 2026-12-09\nowner: Alex')
        astray = self.cap_part("build", "draft", folder="50-designs/big-thing")
        errors = self.errors()
        self.assertTrue(any(e.startswith(f"ERROR {accepted}: status 'accepted' not in ['draft', 'live', 'retired']") for e in errors), errors)
        self.assertTrue(any(e.startswith(f"ERROR {live}: status 'live' not in ['draft', 'proposed'") for e in errors), errors)
        self.assertIn(f"ERROR {astray}: type 'part' belongs in 45-capabilities/", errors)

    def test_coverage_is_full_or_partial(self):
        self.capability(extra="owner: Alex\ncoverage: most")
        self.assertIn(f"ERROR {self.CAP}/validate.md: coverage 'most' not in ['full', 'partial']", self.errors())

    def test_a_note_cannot_rely_on_a_part_that_is_not_written(self):
        self.capability(extra="owner: Alex\ncoverage: partial\nunwritten: [operate]")
        note(self.root, "30-requirements/REQ-001-need.md",
             'type: requirement\nstatus: draft\nsummary: A need.\ncreated: 2026-12-09\ndepends_on: ["[[validate.operate]]"]')
        self.assertIn("ERROR 30-requirements/REQ-001-need.md: depends_on -> [[validate.operate]] not found", self.errors())

    def test_a_part_whose_parent_is_broken_gets_only_the_broken_link_error(self):
        self.capability()
        rel = self.cap_part("rules", "live", "owner: Alex")
        path = self.root / rel
        path.write_text(path.read_text(encoding="utf-8").replace("[[validate]]", "[[validat]]"), encoding="utf-8")
        self.assertEqual(self.errors(), [f"ERROR {rel}: parent -> [[validat]] not found"])

    def test_a_draft_stub_needs_no_owner_and_the_schema_does_not_say_it_does(self):
        self.capability(extra="owner:\ncoverage: partial")
        self.assertEqual(self.errors(), [])
        self.assertNotIn("owner", vault.SCHEMA["types"]["capability"]["required"])

    def test_verified_is_a_date(self):
        self.capability()
        rel = self.cap_part("rules", "draft", "verified: last week")
        self.assertIn(f"WARN  {rel}: verified 'last week' is not a date (YYYY-MM-DD)", self.lint()[1])

    def test_the_hub_and_its_parts_are_named_after_the_folder(self):
        note(self.root, f"{self.CAP}/checks.md", "type: capability\nstatus: draft\nsummary: Checks.\ncreated: 2026-12-09\ncoverage: partial")
        self.assertIn(f"WARN  {self.CAP}/checks.md: the hub is named after its folder (validate.md)", self.lint()[1])

    def test_the_partial_capabilities_view_lists_each_stub_and_what_is_unwritten(self):
        text = (self.root / "90-views" / "partial-capabilities.base").read_text(encoding="utf-8")
        self.assertIn('type == "capability"', text)
        self.assertIn('coverage == "partial"', text)
        self.assertIn("- unwritten", text)


CHANGE_BODY = """# Missing objects

## TL;DR
- **Outcome:** the report lists missing objects.

## Delta
### validate.experience
A panel lists them.

## Acceptance
- [ ] The panel shows the count.
"""


class ChangeVault(TempVault):
    """A vault with a capability, ready for changes and their tasks."""

    def setUp(self):
        super().setUp()
        cap = 'schema: "2.6.0"\nstatus: draft\nsummary: Validate.\ncoverage: partial\ncreated: 2026-12-10'
        note(self.root, "45-capabilities/validate/validate.md", f"type: capability\n{cap}")
        note(self.root, "45-capabilities/validate/validate.experience.md",
             'type: part\nschema: "2.6.0"\nstatus: draft\nsummary: What a user sees.\nparent: "[[validate]]"\ncreated: 2026-12-10')

    def change(self, status: str = "ready", extra: str = 'changes:\n  - "[[validate.experience]]"\nado: [1001]', body: str = CHANGE_BODY, stamp: str = "2.6.0") -> None:
        note(self.root, "55-changes/missing-objects/missing-objects.md",
             f'type: change\nschema: "{stamp}"\nstatus: {status}\nsummary: List missing objects.\ncreated: 2026-12-10\n{extra}', body)

    def task(self, n: int, status: str, extra: str = "origin: plan", stamp: str = "2.6.0") -> None:
        note(self.root, f"55-changes/missing-objects/tasks/missing-objects.t{n}-step.md",
             f'type: task\nschema: "{stamp}"\nstatus: {status}\nsummary: Step {n}.\nparent: "[[missing-objects]]"\norder: {n}\n{extra}\ncreated: 2026-12-10')

    def findings(self) -> list[str]:
        return [line for line in self.lint()[1] if line.startswith(("ERROR", "WARN"))]


class Changes(ChangeVault):
    """ADR-012 and ADR-016: a change is one pull request with a note per task."""

    def test_a_change_with_its_tasks_lints_clean(self):
        self.change()
        self.task(1, sorted(vault.TASK_DONE)[0], "origin: plan\ncommit: a1b2c3")
        self.task(2, vault.TASK_DOING)
        self.assertEqual(self.findings(), [])

    def test_a_change_has_one_story(self):
        self.change(extra='changes:\n  - "[[validate.experience]]"\nado: [1001, 1002]')
        self.assertTrue(any(line.startswith("ERROR") and "one ADO story" in line for line in self.findings()))

    def test_an_open_change_names_the_parts_it_alters(self):
        self.change(status="proposed", extra="ado: [1001]")
        self.assertTrue(any(line.startswith("WARN") and "names no part in 'changes'" in line for line in self.findings()))

    def test_a_ready_change_has_a_delta_for_each_part_it_names(self):
        self.change(body=CHANGE_BODY.replace("### validate.experience", "### something else"))
        self.assertTrue(any("no Delta heading for [[validate.experience]]" in line for line in self.findings()))

    def test_a_change_states_an_outcome_and_a_check(self):
        self.change(body="# Missing objects\n\n## TL;DR\n- Something.\n\n## Delta\n### validate.experience\nText.\n\n## Acceptance\n- [ ] \n")
        found = self.findings()
        self.assertTrue(any("no outcome in the TL;DR" in line for line in found))
        self.assertTrue(any("no check in Acceptance" in line for line in found))

    def test_a_done_task_names_its_commit(self):
        self.change()
        done = sorted(vault.TASK_DONE)[0]
        self.task(1, done)
        self.assertTrue(any(line.startswith("ERROR") and f"a {done} task names its commit" in line for line in self.findings()))

    def test_a_change_that_closes_by_approval_needs_no_commit(self):
        self.change(extra='changes:\n  - "[[validate.experience]]"\nado: [1001]\ncloses_by: approval')
        self.task(1, sorted(vault.TASK_DONE)[0])
        self.assertEqual(self.findings(), [])

    def test_two_doing_tasks_in_one_change_is_a_warning(self):
        self.change()
        self.task(1, vault.TASK_DOING)
        self.task(2, vault.TASK_DOING)
        found = self.findings()
        self.assertTrue(any(line.startswith("WARN") and f"2 tasks are {vault.TASK_DOING}" in line for line in found))
        self.assertEqual(self.lint()[0], 0)

    def test_a_task_names_its_origin_and_order(self):
        self.change()
        self.task(1, "todo", "origin: ")
        self.task(2, "todo", "origin: hunch")
        found = self.findings()
        self.assertTrue(any(line.startswith("WARN") and "t1-step.md: names no origin" in line for line in found))
        self.assertTrue(any(line.startswith("ERROR") and "origin 'hunch'" in line for line in found))

    def test_a_task_whose_parent_is_not_a_change_fails(self):
        note(self.root, "55-changes/stray/tasks/stray.t1-step.md",
             'type: task\nschema: "2.6.0"\nstatus: todo\nsummary: Stray.\nparent: "[[validate]]"\norder: 1\norigin: plan\ncreated: 2026-12-10')
        self.assertTrue(any("a task's parent is its change" in line for line in self.findings()))

    def test_tasks_prints_where_the_change_stands_then_each_task(self):
        self.change(extra='changes:\n  - "[[validate.experience]]"\nado: [1001]\ntasks_planned: 2')
        done = sorted(vault.TASK_DONE)[0]
        self.task(1, done, "origin: plan\ncommit: a1b2c3")
        self.task(2, vault.TASK_DOING)
        self.task(3, "todo", "origin: review")
        self.task(4, "todo", "origin: found")
        code, out, _ = run(self.root, "tasks", "missing-objects")
        self.assertEqual(code, 0)
        lines = out.splitlines()
        self.assertEqual(lines[0], f"missing-objects: 1 of 4 {done}, 2 planned. {vault.TASK_DOING.capitalize()} T2. Added: T3 review, T4 found.")
        self.assertEqual(lines[1], f"T1 | {done} | a1b2c3 | plan | Step 1.")
        self.assertEqual(len(lines), 5)

    def test_tasks_on_a_note_that_is_not_a_change_is_refused(self):
        self.assertEqual(run(self.root, "tasks", "validate")[0], 2)

    def test_the_index_leaves_tasks_out_unless_asked(self):
        self.change()
        self.task(1, "todo")
        self.assertNotIn("missing-objects.t1-step", run(self.root, "index")[1])
        self.assertIn("missing-objects.t1-step", run(self.root, "index", "--tasks")[1])
        self.assertIn("missing-objects.t1-step", run(self.root, "index", "--type", "task")[1])

    def test_impact_on_a_part_lists_each_open_change_that_names_it(self):
        self.change()
        note(self.root, "55-changes/evidence/evidence.md",
             'type: change\nschema: "2.6.0"\nstatus: proposed\nsummary: Evidence sentences.\ncreated: 2026-12-10\nchanges:\n  - "[[validate.experience]]"')
        note(self.root, "55-changes/gone/gone.md",
             f'type: change\nschema: "2.6.0"\nstatus: {sorted(vault.CHANGE_CLOSED)[0]}\nsummary: Gone.\ncreated: 2026-12-10\nchanges:\n  - "[[validate.experience]]"')
        out = run(self.root, "impact", "validate.experience")[1]
        self.assertIn("1 link away | missing-objects | change | ready | via changes:validate.experience", out)
        self.assertIn("1 link away | evidence | change | proposed | via changes:validate.experience", out)
        self.assertNotIn("| gone |", out)

    def test_migrate_adds_the_close_properties_to_an_open_change(self):
        self.change(status="in-progress")
        path = self.root / "55-changes/missing-objects/missing-objects.md"
        path.write_text(path.read_text(encoding="utf-8").replace('schema: "2.7.0"', 'schema: "2.6.0"').replace('schema: "2.6.0"', 'schema: "2.6.0"'), encoding="utf-8")
        out = run(self.root, "migrate")[1]
        self.assertIn(f"55-changes/missing-objects/missing-objects.md: 2.6.0 -> {vault.TEMPLATE_VERSION['change']} (adds closed_on, adds merged_by, adds approved_by, adds confirmed_by, adds close_draft, adds parent, adds order, adds epic, adds repo)", out)
        props = vault.parse_frontmatter(path.read_text(encoding="utf-8"))[0]
        self.assertEqual(props["schema"], vault.TEMPLATE_VERSION["change"])

    def test_a_closed_change_fails_until_the_close_ships(self):
        closed = sorted(vault.CHANGE_CLOSED)[0]
        self.change(status=closed)
        self.assertTrue(any(line.startswith("ERROR") and "only through its close" in line for line in self.findings()))

    def test_a_task_with_no_stamp_is_judged_from_the_version_that_added_tasks(self):
        """Jordan, PR 130368: a hand-made task has no stamp, but cannot predate its type."""
        self.change()
        self.task(1, sorted(vault.TASK_DONE)[0])
        path = self.root / "55-changes/missing-objects/tasks/missing-objects.t1-step.md"
        path.write_text(path.read_text(encoding="utf-8").replace('schema: "2.6.0"\n', ""), encoding="utf-8")
        self.assertTrue(any(line.startswith("ERROR") and "names its commit" in line for line in self.findings()))

    def test_a_closed_change_with_no_stamp_fails(self):
        closed = sorted(vault.CHANGE_CLOSED)[0]
        note(self.root, "55-changes/hand-made/hand-made.md", f"type: change\nstatus: {closed}\nsummary: Made by hand.\ncreated: 2026-12-10")
        self.assertTrue(any(line.startswith("ERROR") and "hand-made.md" in line and "only through its close" in line for line in self.findings()))

    def test_the_task_counts_on_a_change_match_its_task_notes(self):
        self.change(extra='changes:\n  - "[[validate.experience]]"\nado: [1001]\ntasks_done: 2\ntasks_total: 2')
        self.task(1, sorted(vault.TASK_DONE)[0], "origin: plan\ncommit: a1b2c3")
        self.task(2, vault.TASK_DOING)
        found = self.findings()
        self.assertIn(True, [line.startswith("WARN") and "tasks_done is 2, but the task notes give 1" in line for line in found])
        self.assertFalse(any("tasks_total" in line for line in found))

    def test_two_tasks_of_a_change_with_one_order_is_a_warning(self):
        self.change()
        self.task(1, "todo")
        note(self.root, "55-changes/missing-objects/tasks/missing-objects.t1-again.md",
             'type: task\nschema: "2.6.0"\nstatus: todo\nsummary: Again.\nparent: "[[missing-objects]]"\norder: 1\norigin: plan\ncreated: 2026-12-10')
        self.assertTrue(any(line.startswith("WARN") and "2 tasks share order 1" in line for line in self.findings()))

    def test_a_finished_change_stamped_before_the_rules_is_not_checked_by_them(self):
        closed = sorted(vault.CHANGE_CLOSED)[0]
        note(self.root, "55-changes/old-request/old-request.md",
             f'type: change\nschema: "2.5.0"\nstatus: {closed}\nsummary: An old request.\ncreated: 2026-11-01\nado: [1, 2]')
        self.assertFalse(any("old-request" in line for line in self.findings()))


REQUEST = """# {id}: {title}

**Change to:** scope

**Ask:** {ask}

**Impact:** none found.

**Decision:** {decision}
"""


class TaskNeeds(ChangeVault):
    """ADR-027: a task names the tasks it needs, and tasks that do not need each other may be in hand together."""

    NEW = "2.11.0"

    def findings(self, table: bool = False) -> list[str]:
        """Lint findings; those about the written task table only when ``table`` is set."""
        return [line for line in super().findings() if table or "task table" not in line]

    def test_the_task_template_has_the_property_and_the_section(self):
        text = (self.root / "_meta" / "templates" / "task.md").read_text(encoding="utf-8")
        self.assertIn("depends_on: []", text)
        self.assertIn("## Needs", text)

    def test_two_doing_tasks_raise_nothing_in_a_change_made_from_the_new_schema(self):
        self.change(stamp=self.NEW)
        self.task(1, vault.TASK_DOING, stamp=self.NEW)
        self.task(2, vault.TASK_DOING, stamp=self.NEW)
        self.assertEqual(self.findings(), [])

    def needs(self, *orders: int) -> str:
        links = ", ".join(f'"[[missing-objects.t{n}-step]]"' for n in orders)
        return f"origin: plan\ndepends_on: [{links}]"

    def test_a_task_that_needs_finished_tasks_lints_clean(self):
        self.change(stamp=self.NEW)
        self.task(1, sorted(vault.TASK_DONE)[0], "origin: plan\ncommit: a1b2c3", stamp=self.NEW)
        self.task(2, "dropped", stamp=self.NEW)
        self.task(3, vault.TASK_DOING, self.needs(1, 2), stamp=self.NEW)
        self.task(4, "todo", self.needs(3), stamp=self.NEW)
        self.assertEqual(self.findings(), [])

    def test_a_need_that_is_not_a_task_of_the_same_change_fails(self):
        self.change(stamp=self.NEW)
        self.task(1, "todo", 'origin: plan\ndepends_on: ["[[validate.experience]]"]', stamp=self.NEW)
        note(self.root, "55-changes/other/other.md", f'type: change\nschema: "{self.NEW}"\nstatus: proposed\nsummary: Other.\ncreated: 2026-12-14', CHANGE_BODY)
        note(self.root, "55-changes/other/tasks/other.t1-step.md",
             f'type: task\nschema: "{self.NEW}"\nstatus: todo\nsummary: Other step.\nparent: "[[other]]"\norder: 1\norigin: plan\ncreated: 2026-12-14')
        self.task(2, "todo", 'origin: plan\ndepends_on: ["[[other.t1-step]]"]', stamp=self.NEW)
        found = [line for line in self.findings() if "not a task of the same change" in line]
        self.assertEqual(len(found), 2, self.findings())
        self.assertTrue(all(line.startswith("ERROR") for line in found))

    def test_a_need_with_a_higher_order_and_a_circle_of_needs_fail(self):
        self.change(stamp=self.NEW)
        self.task(1, "todo", self.needs(2), stamp=self.NEW)
        self.task(2, "todo", self.needs(1), stamp=self.NEW)
        found = [line for line in self.findings() if "whose order is not lower" in line]
        self.assertEqual(len(found), 1, self.findings())
        self.assertTrue(found[0].startswith("ERROR") and "t1-step.md: needs T2" in found[0])
        self.task(3, "todo", self.needs(3), stamp=self.NEW)
        self.assertTrue(any("t3-step.md: needs T3" in line for line in self.findings()))

    def test_a_task_started_before_its_need_is_finished_is_a_warning(self):
        self.change(stamp=self.NEW)
        self.task(1, "todo", stamp=self.NEW)
        self.task(2, vault.TASK_DOING, self.needs(1), stamp=self.NEW)
        found = self.findings()
        self.assertTrue(any(line.startswith("WARN") and "t2-step.md: is doing, but T1, which it needs, is todo" in line for line in found), found)
        self.assertEqual(self.lint()[0], 0)

    def test_a_task_stamped_before_the_rules_is_not_checked_by_them(self):
        self.change()
        self.task(1, vault.TASK_DOING, self.needs(2))
        self.task(2, "todo")
        self.assertEqual(self.findings(), [])

    def test_two_doing_tasks_in_an_older_change_still_warn(self):
        self.change(stamp="2.10.0")
        self.task(1, vault.TASK_DOING, stamp=self.NEW)
        self.task(2, vault.TASK_DOING, stamp=self.NEW)
        self.assertTrue(any(f"2 tasks are {vault.TASK_DOING}" in line for line in self.findings()))

    def five_tasks(self) -> None:
        """The example of ADR-027: T3 needs T1 and T2, T4 needs T3, and T5 needs none."""
        done = sorted(vault.TASK_DONE)[0]
        self.change(stamp=self.NEW)
        self.task(1, done, "origin: plan\ncommit: a1b2c3\ndepends_on: []", stamp=self.NEW)
        self.task(2, done, "origin: plan\ncommit: b2c3d4\ndepends_on: []", stamp=self.NEW)
        self.task(3, vault.TASK_DOING, self.needs(1, 2), stamp=self.NEW)
        self.task(4, "todo", self.needs(3), stamp=self.NEW)
        self.task(5, "todo", "origin: plan\ndepends_on: []", stamp=self.NEW)

    def test_tasks_names_the_tasks_that_can_start_and_each_tasks_needs(self):
        self.five_tasks()
        lines = run(self.root, "tasks", "missing-objects")[1].splitlines()
        done = sorted(vault.TASK_DONE)[0]
        self.assertEqual(lines[0], f"missing-objects: 2 of 5 {done}. {vault.TASK_DOING.capitalize()} T3. Can start: T5.")
        self.assertEqual(lines[3], f"T3 | {vault.TASK_DOING} | - | plan | Step 3. | needs T1, T2")
        self.assertEqual(lines[5], "T5 | todo | - | plan | Step 5.")

    def test_a_change_planned_before_needs_says_nothing_about_what_can_start(self):
        self.change()
        self.task(1, "todo")
        self.task(2, "todo", "origin: plan\ndepends_on: []")
        self.assertNotIn("Can start", run(self.root, "tasks", "missing-objects")[1])

    def table(self) -> str:
        return run(self.root, "tasks", "missing-objects", "--table")[1].strip()

    def with_table(self, table: str) -> None:
        self.change(stamp=self.NEW, body=CHANGE_BODY + f"\n## Tasks\n{table}\n\n![[change-tasks.base]]\n")

    def test_the_table_command_prints_a_row_per_task_with_its_needs(self):
        self.five_tasks()
        lines = self.table().splitlines()
        self.assertEqual(lines[0], "| ID | Task | Intent | Needs |")
        self.assertEqual(lines[2], "| T1 | [[missing-objects.t1-step]] | Step 1 | none |")
        self.assertEqual(lines[4], "| T3 | [[missing-objects.t3-step]] | Step 3 | T1, T2 |")
        self.assertEqual(len(lines), 7)

    def test_a_change_with_the_written_table_and_the_embedded_view_lints_clean(self):
        self.five_tasks()
        self.with_table(self.table().replace("| T3 |\n", "| T3: same file |\n"))
        self.assertEqual(self.findings(table=True), [])

    def test_a_pipe_in_a_summary_does_not_break_the_printed_table(self):
        self.change(stamp=self.NEW)
        self.task(1, "todo", "origin: plan\ndepends_on: []", stamp=self.NEW)
        note(self.root, "55-changes/missing-objects/tasks/missing-objects.t2-step.md",
             f'type: task\nschema: "{self.NEW}"\nstatus: todo\nsummary: Read a | b columns.\nparent: "[[missing-objects]]"\norder: 2\n{self.needs(1)}\ncreated: 2026-12-10')
        table = self.table()
        self.assertIn("| T2 | [[missing-objects.t2-step]] | Read a \\| b columns | T1 |", table)
        self.with_table(table)
        self.assertEqual(self.findings(table=True), [])

    def test_a_reason_that_names_another_task_is_not_a_need(self):
        self.five_tasks()
        table = self.table().replace("| T3 |\n", "| T3: same file as T2 |\n").replace("| T1, T2 |", "| T1: the query, as T2 does, T2 |")
        self.with_table(table)
        self.assertEqual(self.findings(table=True), [])
        self.with_table(table.replace("| T3: same file as T2 |", "| T2: same file as T3 |"))
        self.assertIn("T4 lists other needs", " ".join(self.findings(table=True)))

    def test_a_new_change_with_tasks_and_no_table_is_a_warning(self):
        self.five_tasks()
        found = [line for line in self.findings(table=True) if "task table" in line]
        self.assertEqual(len(found), 1, self.findings(table=True))
        self.assertTrue(found[0].startswith("WARN") and "has no task table" in found[0] and "tasks missing-objects --table" in found[0])

    def test_a_table_that_drifts_from_the_task_notes_is_a_warning(self):
        self.five_tasks()
        table = self.table()
        self.with_table(table)
        self.task(4, "todo", self.needs(2, 3), stamp=self.NEW)  # a need edited in the task note only
        self.task(6, "todo", "origin: found\ndepends_on: []", stamp=self.NEW)  # a task added with no row
        found = " ".join(line for line in self.findings(table=True) if "task table" in line)
        self.assertIn("T4 lists other needs", found)
        self.assertIn("T6 has no row", found)
        self.with_table(table + "\n| T9 | [[validate.experience]] | Not a task | none |")
        self.assertIn("[[validate.experience]] is not a task of this change", " ".join(self.findings(table=True)))

    def test_a_change_from_before_the_table_is_not_asked_for_one(self):
        self.change()
        self.task(1, "todo")
        self.assertEqual(self.findings(table=True), [])

    def test_a_view_embedded_by_name_resolves_and_a_missing_one_does_not(self):
        self.change(stamp=self.NEW, body=CHANGE_BODY + "\n![[change-tasks.base]]\n![[no-such-view.base]]\n")
        found = self.findings(table=True)
        self.assertFalse(any("change-tasks.base" in line for line in found), found)
        self.assertTrue(any("body link [[no-such-view.base]] not found" in line for line in found), found)

    def task_text(self, n: int) -> str:
        return (self.root / f"55-changes/missing-objects/tasks/missing-objects.t{n}-step.md").read_text(encoding="utf-8")

    def first_line(self) -> str:
        return run(self.root, "tasks", "missing-objects")[1].splitlines()[0]

    def test_migrate_adds_the_property_to_an_open_task_and_stamps_it(self):
        self.change()
        self.task(1, "todo")
        self.assertEqual(run(self.root, "migrate")[0], 0)
        self.assertIn("depends_on: []", self.task_text(1))
        self.assertIn(f'schema: "{vault.TEMPLATE_VERSION["task"]}"', self.task_text(1))

    def in_flight(self) -> None:
        """A change planned in order under the old rule: T1 finished, T2 in hand, T3 and T4 waiting."""
        self.change(status="in-progress", stamp="2.10.0")
        self.task(1, sorted(vault.TASK_DONE)[0], "origin: plan\ncommit: a1b2c3")
        self.task(2, vault.TASK_DOING)
        self.task(3, "todo")
        self.task(4, "todo")

    def test_migrate_keeps_the_order_of_a_change_in_progress(self):
        self.in_flight()
        before = self.first_line()
        self.assertNotIn("Can start", before)
        out = run(self.root, "migrate")[1]
        self.assertIn("needs T2, the task before it", out)
        self.assertEqual(self.first_line(), before)  # nothing new can start: T3 waits for T2, and T4 for T3
        self.assertIn('depends_on: ["[[missing-objects.t1-step]]"]', self.task_text(2))
        self.assertIn('depends_on: ["[[missing-objects.t3-step]]"]', self.task_text(4))
        self.assertNotIn("depends_on", self.task_text(1))  # a finished task keeps its text and its stamp
        table = self.table().splitlines()
        self.assertEqual(table[4], "| T3 | [[missing-objects.t3-step]] | Step 3 | T2 |")
        self.assertFalse([line for line in self.findings() if line.startswith("ERROR") or "which it needs" in line], self.findings())

    def test_a_dry_run_of_migrate_names_the_need_and_writes_nothing(self):
        self.in_flight()
        out = run(self.root, "migrate", "--dry-run")[1]
        self.assertIn("needs T3, the task before it", out)
        self.assertNotIn("depends_on", self.task_text(4))

    def test_a_task_from_the_new_template_does_not_turn_needs_on_for_an_older_change(self):
        self.in_flight()
        self.task(5, "todo", "origin: found\ndepends_on: []", stamp=self.NEW)
        self.assertNotIn("Can start", self.first_line())
        self.task(1, vault.TASK_DOING)
        self.assertTrue(any(f"2 tasks are {vault.TASK_DOING}" in line for line in self.findings()))  # the old rule still holds
        self.task(1, sorted(vault.TASK_DONE)[0], "origin: plan\ncommit: a1b2c3")
        run(self.root, "migrate")
        self.assertIn('depends_on: ["[[missing-objects.t4-step]]"]', self.task_text(5))  # already stamped, and still given its place
        self.assertNotIn("Can start", self.first_line())

    def test_migrate_leaves_a_need_that_a_task_already_names(self):
        self.in_flight()
        self.task(4, "todo", self.needs(1), stamp=self.NEW)
        run(self.root, "migrate")
        self.assertIn('depends_on: ["[[missing-objects.t1-step]]"]', self.task_text(4))


class Epics(ChangeVault):
    """ADR-025 and ADR-026: a change names its design in parent and its epic in epic; an epic is its own type."""

    def test_the_schema_has_an_epic_type_beside_the_change_with_the_same_statuses(self):
        self.assertEqual(vault.TYPE_FOLDER["epic"], vault.TYPE_FOLDER["change"])
        self.assertEqual(vault.TYPE_STATUSES["epic"], vault.TYPE_STATUSES["change"])
        self.assertIn("epic", vault.HUB_TYPES)
        self.assertIn("epic", vault.RELATIONS)
        self.assertNotIn("epic", vault.IMPACT_REVERSE)

    def test_the_change_template_has_parent_order_and_epic(self):
        props = vault.parse_frontmatter((self.root / "_meta" / "templates" / "change.md").read_text(encoding="utf-8"))[0]
        self.assertTrue({"parent", "order", "epic"} <= set(props))

    def test_an_epic_in_its_folder_with_its_changes_lints_clean(self):
        note(self.root, "50-designs/report/report.md", 'type: design\nschema: "2.5.0"\nstatus: accepted\nsummary: Report.\ncreated: 2026-12-10')
        note(self.root, "55-changes/report-rework/report-rework.md",
             'type: epic\nschema: "2.12.0"\nstatus: ready\nsummary: Rework the report.\nparent: "[[report]]"\ncreated: 2026-12-10')
        self.change(stamp="2.12.0", extra='parent: "[[report]]"\norder: 1\nepic: "[[report-rework]]"\nchanges:\n  - "[[validate.experience]]"\nado: [1001]')
        self.assertEqual([line for line in self.findings() if "task table" not in line], [])

    def test_migrate_adds_the_three_properties_to_an_open_change_and_leaves_a_closed_one(self):
        self.change(status="in-progress", stamp="2.11.0")
        closed = sorted(vault.CHANGE_CLOSED)[0]
        note(self.root, "55-changes/old-fix/old-fix.md", f'type: change\nschema: "2.11.0"\nstatus: {closed}\nsummary: Old.\ncreated: 2026-12-10')
        out = run(self.root, "migrate")[1]
        self.assertIn("missing-objects.md: 2.11.0 -> 2.14.0 (adds parent, adds order, adds epic, adds repo)", out)
        props = vault.parse_frontmatter((self.root / "55-changes/missing-objects/missing-objects.md").read_text(encoding="utf-8"))[0]
        self.assertTrue({"parent", "order", "epic"} <= set(props))
        self.assertEqual(props["schema"], vault.TEMPLATE_VERSION["change"])
        old = (self.root / "55-changes/old-fix/old-fix.md").read_text(encoding="utf-8")
        self.assertIn('schema: "2.11.0"', old)
        self.assertNotIn("epic:", old)


class EpicLint(ChangeVault):
    """ADR-025, ADR-026, ADR-028: lint holds a change's parent, order, and epic, and an epic's status follows its changes."""

    def setUp(self):
        super().setUp()
        note(self.root, "50-designs/report/report.md", 'type: design\nschema: "2.5.0"\nstatus: accepted\nsummary: Report.\ncreated: 2026-12-10')

    def epic(self, status: str, parent: str = "report") -> None:
        note(self.root, "55-changes/report-rework/report-rework.md",
             f'type: epic\nschema: "2.12.0"\nstatus: {status}\nsummary: Rework the report.\nparent: "[[{parent}]]"\ncreated: 2026-12-10')

    def work(self, slug: str, status: str, order: int | None = None, parent: str = "report", epic: str = "report-rework", stamp: str = "2.12.0") -> None:
        extra = f'parent: "[[{parent}]]"\n' + (f"order: {order}\n" if order else "") + (f'epic: "[[{epic}]]"\n' if epic else "")
        note(self.root, f"55-changes/{slug}/{slug}.md",
             f'type: change\nschema: "{stamp}"\nstatus: {status}\nsummary: Step.\ncreated: 2026-12-10\n{extra}changes:\n  - "[[validate.experience]]"\nado: [1001]', CHANGE_BODY)

    def lines(self, word: str) -> list[str]:
        return [line for line in self.findings() if word in line]

    def test_a_parent_that_is_not_a_design_fails(self):
        self.epic("ready")
        self.work("first", "ready", parent="validate")
        self.assertTrue(any(line.startswith("ERROR") and "names its design in 'parent'" in line for line in self.lines("first.md")))

    def test_an_epic_whose_parent_is_not_a_design_fails(self):
        self.epic("proposed", parent="validate")
        self.assertTrue(any(line.startswith("ERROR") and "names its design in 'parent'" in line for line in self.lines("report-rework.md")))

    def test_an_epic_property_that_is_not_an_epic_fails(self):
        self.work("first", "ready", epic="report")
        self.assertTrue(any(line.startswith("ERROR") and "names an epic note" in line for line in self.lines("first.md")))

    def test_a_change_whose_epic_is_under_another_design_warns(self):
        note(self.root, "50-designs/audit/audit.md", 'type: design\nschema: "2.5.0"\nstatus: accepted\nsummary: Audit.\ncreated: 2026-12-10')
        self.epic("ready")
        self.work("first", "ready", order=1)
        self.assertEqual([line for line in self.lines("first.md") if "one goal under one design" in line], [])
        self.work("first", "ready", order=1, parent="audit")
        self.assertTrue(any(line.startswith("WARN") and "is under [[report]], but the change is under [[audit]]" in line for line in self.lines("first.md")))
        note(self.root, "55-changes/report-rework/report-rework.md",
             'type: epic\nschema: "2.12.0"\nstatus: ready\nsummary: Rework the report.\ncreated: 2026-12-10')
        self.assertEqual([line for line in self.lines("first.md") if "one goal under one design" in line], [])

    def test_two_changes_of_one_design_that_share_an_order_fail(self):
        self.epic("ready")
        self.work("first", "ready", order=1)
        self.work("second", "proposed", order=1)
        self.work("third", "proposed", order=2)
        self.assertTrue(any(line.startswith("ERROR") and "shares order 1 with second" in line for line in self.lines("first.md")))
        self.assertEqual([line for line in self.lines("third.md") if "order" in line], [])

    def test_a_change_stamped_before_the_rules_is_not_held_to_them(self):
        self.work("first", "ready", parent="validate", epic="report", stamp="2.11.0")
        self.assertEqual([line for line in self.lines("first.md") if "parent" in line or "epic" in line], [])

    def test_an_epic_with_no_change_is_proposed(self):
        self.epic("proposed")
        self.assertEqual(self.lines("report-rework.md"), [])
        self.epic("ready")
        self.assertTrue(any(line.startswith("WARN") and "has no change yet, which gives proposed" in line for line in self.lines("report-rework.md")))

    def test_each_row_of_the_epic_status_table(self):
        closed, dropped = sorted(vault.CHANGE_CLOSED)[0], vault.EPIC_DROPPED
        rows = [  # the changes' statuses -> the epic's status
            (["proposed", "proposed"], "proposed"),
            (["ready", "proposed"], "ready"),
            (["in-progress", "ready"], "in-progress"),
            ([closed, "proposed"], "in-progress"),
            ([closed, dropped], closed),
            ([dropped, dropped], dropped),
        ]
        for statuses, want in rows:
            with self.subTest(changes=statuses):
                changes = [type("C", (), {"status": s})() for s in statuses]
                self.assertEqual(vault.epic_status(changes), want)
        self.epic("in-progress")
        self.work("first", "ready", order=1)
        self.assertTrue(any(line.startswith("WARN") and "which gives ready" in line for line in self.lines("report-rework.md")))
        self.epic("ready")
        self.assertEqual(self.lines("report-rework.md"), [])


class ShortNames(ChangeVault):
    """ADR-028: a change with an order prints as C3 and its tasks as T3.5, each beside the note's name."""

    def plan(self, order: str) -> None:
        note(self.root, "50-designs/report/report.md", 'type: design\nschema: "2.5.0"\nstatus: accepted\nsummary: Report.\ncreated: 2026-12-10')
        self.change(status="in-progress", stamp="2.12.0", extra=f'parent: "[[report]]"\n{order}changes:\n  - "[[validate.experience]]"\nado: [1001]')
        for n in range(1, 5):
            self.task(n, sorted(vault.TASK_DONE)[0], "origin: plan\ncommit: a1b2c3", stamp="2.12.0")
        self.task(5, "todo", 'origin: plan\ndepends_on: ["[[missing-objects.t4-step]]"]', stamp="2.12.0")

    def test_a_change_with_an_order_prints_c3_and_t3_5_beside_the_names(self):
        self.plan("order: 3\n")
        lines = run(self.root, "tasks", "missing-objects")[1].splitlines()
        self.assertTrue(lines[0].startswith("C3 missing-objects: 4 of 5"), lines[0])
        self.assertIn("Can start: T3.5.", lines[0])
        self.assertTrue(lines[5].startswith("T3.5 missing-objects.t5-step | todo |"), lines[5])
        self.assertTrue(lines[5].endswith("| needs T3.4"), lines[5])

    def test_the_table_uses_t3_5_and_lint_reads_it_back(self):
        self.plan("order: 3\n")
        table = run(self.root, "tasks", "missing-objects", "--table")[1].strip()
        self.assertIn("| T3.5 | [[missing-objects.t5-step]] | Step 5 | T3.4 |", table)
        path = self.root / "55-changes/missing-objects/missing-objects.md"
        path.write_text(path.read_text(encoding="utf-8") + f"\n## Tasks\n\n{table}\n", encoding="utf-8")
        self.assertEqual([line for line in self.findings() if "task table" in line], [])

    def test_a_change_with_no_order_prints_as_before(self):
        self.plan("")
        lines = run(self.root, "tasks", "missing-objects")[1].splitlines()
        self.assertTrue(lines[0].startswith("missing-objects: 4 of 5"), lines[0])
        self.assertTrue(lines[5].startswith("T5 | todo |"), lines[5])
        self.assertIn("| T5 | [[missing-objects.t5-step]] | Step 5 | T4 |", run(self.root, "tasks", "missing-objects", "--table")[1])


class WorkCommand(TempVault):
    """vault-v3.change: vault.py work prints a design's or an epic's changes, grouped by epic, with what can start."""

    def setUp(self):
        super().setUp()
        note(self.root, "50-designs/report/report.md", 'type: design\nschema: "2.5.0"\nstatus: accepted\nsummary: Report.\ncreated: 2026-12-10')
        for slug, status in (("columns", "in-progress"), ("exports", "ready")):
            note(self.root, f"55-changes/{slug}/{slug}.md",
                 f'type: epic\nschema: "2.12.0"\nstatus: {status}\nsummary: E.\nparent: "[[report]]"\ncreated: 2026-12-10')
        self.work("new-column", "in-progress", 1, "columns")
        self.work("old-column", "ready", 2, "columns", needs="new-column")
        self.work("new-export", "ready", 3, "exports")
        self.work("fix-typo", "proposed", None, None)
        task = 'type: task\nschema: "2.12.0"\nsummary: Step {n}.\nparent: "[[new-column]]"\norigin: plan\ncreated: 2026-12-10\norder: {n}\nstatus: {status}'
        note(self.root, "55-changes/new-column/tasks/new-column.t1-a.md", task.format(n=1, status=sorted(vault.TASK_DONE)[0]) + "\ncommit: a1b2c3")
        note(self.root, "55-changes/new-column/tasks/new-column.t2-b.md", task.format(n=2, status="todo") + '\ndepends_on: ["[[new-column.t1-a]]"]')

    def work(self, slug, status, order, epic, needs=None):
        extra = 'parent: "[[report]]"\n' + (f"order: {order}\n" if order else "") + (f'epic: "[[{epic}]]"\n' if epic else "")
        extra += f'depends_on: ["[[{needs}]]"]\n' if needs else ""
        note(self.root, f"55-changes/{slug}/{slug}.md", f'type: change\nschema: "2.12.0"\nstatus: {status}\nsummary: S.\ncreated: 2026-12-10\n{extra}')

    def test_a_design_groups_its_changes_by_epic_with_what_can_start(self):
        code, out, _ = run(self.root, "work", "report")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "report: design, accepted. 4 change(s) in 2 epic(s), 1 in none. In-progress: C1 new-column. Can start: C3 new-export.",
            "Epic columns: in-progress",
            "  C1 new-column | in-progress | 1 of 2 done | can start T1.2",
            "  C2 old-column | ready | 0 of 0 done | needs C1 new-column",
            "Epic exports: ready",
            "  C3 new-export | ready | 0 of 0 done | can start",
            "No epic",
            "  fix-typo | proposed | 0 of 0 done",
        ])

    def test_a_need_that_is_not_waiting_prints_its_own_status(self):
        closed = sorted(vault.CHANGE_CLOSED)[0]
        self.work("new-export", "ready", 3, "exports", needs="old-column")
        for status in (closed, vault.EPIC_DROPPED):
            with self.subTest(need=status):
                path = self.root / "55-changes/old-column/old-column.md"
                text = re.sub(r"(?m)^status: .*$", f"status: {status}", path.read_text(encoding="utf-8"))
                path.write_text(text, encoding="utf-8")
                out = run(self.root, "work", "exports")[1]
                self.assertIn(f"needs C2 old-column ({status}) | can start", out)

    def test_an_epic_lists_only_its_changes_and_says_when_its_status_is_wrong(self):
        path = self.root / "55-changes/exports/exports.md"
        path.write_text(path.read_text(encoding="utf-8").replace("status: ready", "status: proposed"), encoding="utf-8")
        out = run(self.root, "work", "exports")[1].splitlines()
        self.assertEqual(out, [
            "exports: epic, proposed. 1 change(s). Can start: C3 new-export.",
            "Epic exports: proposed (its changes give ready)",
            "  C3 new-export | ready | 0 of 0 done | can start",
        ])

    def test_a_name_that_is_neither_a_design_nor_an_epic_is_refused_and_nothing_is_written(self):
        before = {p: p.read_bytes() for p in self.root.rglob("*.md")}
        code, _, err = run(self.root, "work", "new-column")
        self.assertEqual(code, 2)
        self.assertIn("not a design or an epic", err)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*.md")})


class WorkViews(TempVault):
    """vault-v3.change: a design hub and an epic embed their changes, and work.base is the board of open changes."""

    def view(self, name: str) -> str:
        return (ASSETS / "managed" / "90-views" / name).read_text(encoding="utf-8")

    def test_the_hub_and_epic_views_show_only_the_changes_that_name_them(self):
        self.assertIn("parent.asFile().name == this.file.name", self.view("design-work.base"))
        self.assertIn("property: epic", self.view("design-work.base"))
        self.assertIn("epic.asFile().name == this.file.name", self.view("epic.base"))
        for name in ("design-work.base", "epic.base", "work.base"):
            self.assertIn('type == "change"', self.view(name))

    def test_the_board_leaves_out_closed_changes_and_has_review_and_blocked_tabs(self):
        text = self.view("work.base")
        order = re.search(r"groupOrder:\n((?:\s+- .*\n)+)", text).group(1)
        self.assertNotIn("closed", order)
        for tab in ("name: Board", "name: By repo", "name: In review", "name: Blocked"):
            self.assertIn(tab, text)

    def test_every_tab_that_home_embeds_exists(self):
        home = (ASSETS / "seed" / "home.md").read_text(encoding="utf-8")
        tabs = re.findall(r"!\[\[([\w-]+\.base)#([^\]]+)\]\]", home)
        self.assertTrue(tabs)
        for view, tab in tabs:
            self.assertIn(f"name: {tab}\n", self.view(view))

    def test_the_design_and_epic_templates_embed_their_views(self):
        templates = ASSETS / "managed" / "_meta" / "templates"
        self.assertIn("![[design-work.base]]", (templates / "design.md").read_text(encoding="utf-8"))
        self.assertIn("![[epic.base]]", (templates / "epic.md").read_text(encoding="utf-8"))

    def test_nothing_the_kit_ships_asks_for_a_plan(self):
        managed = ASSETS / "managed"
        self.assertFalse((managed / "_meta" / "templates" / "plan.md").exists())
        for path in managed.rglob("*.md"):
            if path.name != "schema.md":  # the schema says what became of plans
                with self.subTest(note=path.name):
                    self.assertNotRegex(path.read_text(encoding="utf-8"), r"\.plan\]\]|\(plan\)|[Ii]mplementation plan")

    def test_a_plan_part_from_before_still_passes_lint(self):
        note(self.root, "50-designs/report/report.md", 'type: design\nschema: "2.12.0"\nstatus: accepted\nsummary: Report.\ncreated: 2026-12-10')
        note(self.root, "50-designs/report/report.plan.md",
             'type: part\nschema: "2.5.0"\nstatus: superseded\nsummary: Plan.\nparent: "[[report]]"\ncreated: 2026-12-10')
        code, lines = self.lint()
        self.assertEqual(code, 0, lines)
        self.assertNotIn("report.plan", " ".join(lines))

    def test_migrate_adds_the_work_section_to_an_open_design_once_and_leaves_a_finished_one(self):
        open_hub = note(self.root, "50-designs/report/report.md", 'type: design\nschema: "2.5.0"\nstatus: accepted\nsummary: Report.\ncreated: 2026-12-10')
        done = note(self.root, "50-designs/old/old.md", f'type: design\nschema: "2.5.0"\nstatus: {vault.SHIPPED}\nsummary: Old.\ncreated: 2026-12-10')
        out = run(self.root, "migrate")[1]
        self.assertIn("50-designs/report/report.md: 2.5.0 -> 2.14.0 (adds the Work section, adds projects)", out)
        text = open_hub.read_text(encoding="utf-8")
        self.assertEqual(text.count("![[design-work.base]]"), 1)
        self.assertNotIn("design-work", done.read_text(encoding="utf-8"))
        run(self.root, "migrate")
        self.assertEqual(open_hub.read_text(encoding="utf-8"), text)


class ChangeRequestsMove(TempVault):
    """ADR-020: a v2 change request (CHG-nnn) becomes a change. Open ones take the new shape; finished ones keep theirs."""

    def setUp(self):
        super().setUp()
        self.open = note(self.root, "10-project/CHG-001-add-export.md",
                         'type: change\nschema: "2.5.0"\nid: CHG-001\nstatus: accepted\nsummary: Add an export.\ncreated: 2026-11-01',
                         REQUEST.format(id="CHG-001", title="Add export", ask="Add a CSV export.", decision="approved, by Alex"))
        self.done = note(self.root, "10-project/CHG-002-old-scope.md",
                         f'type: change\nschema: "2.5.0"\nid: CHG-002\nstatus: {vault.SHIPPED}\nsummary: Old scope.\ncreated: 2026-10-01',
                         REQUEST.format(id="CHG-002", title="Old scope", ask="Drop the PDF.", decision="approved"))
        self.rejected = note(self.root, "10-project/CHG-003-nope.md",
                             'type: change\nschema: "2.5.0"\nid: CHG-003\nstatus: proposed\nsummary: Nope.\ncreated: 2026-10-01',
                             REQUEST.format(id="CHG-003", title="Nope", ask="Add a fax.", decision="rejected, by Jordan"))

    def snapshot(self) -> dict[Path, bytes]:
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_a_dry_run_lists_each_request_and_changes_nothing(self):
        before = self.snapshot()
        out = run(self.root, "migrate", "--dry-run")[1]
        self.assertEqual(before, self.snapshot())
        self.assertIn("[DRY] would move    10-project/CHG-001-add-export.md -> 55-changes/CHG-001-add-export/CHG-001-add-export.md", out)
        self.assertIn("CHG-002-old-scope.md", out)
        self.assertIn("keeps its text and its 2.5.0 stamp", out)

    def test_the_run_moves_each_request_and_lints_clean(self):
        run(self.root, "migrate")
        work = self.root / "55-changes"
        moved_open = work / "CHG-001-add-export" / "CHG-001-add-export.md"
        moved_done = work / "CHG-002-old-scope" / "CHG-002-old-scope.md"
        moved_rejected = work / "CHG-003-nope" / "CHG-003-nope.md"
        self.assertFalse(self.open.exists())
        props, body = vault.parse_frontmatter(moved_open.read_text(encoding="utf-8"))
        self.assertEqual((props["status"], props["schema"]), ("ready", vault.TEMPLATE_VERSION["change"]))
        self.assertIn("- **Outcome:** Add a CSV export.", body)
        self.assertIn("**Impact:** none found.", body)  # nothing is lost
        props, body = vault.parse_frontmatter(moved_done.read_text(encoding="utf-8"))
        self.assertEqual((props["status"], props["schema"]), (sorted(vault.CHANGE_CLOSED)[0], "2.5.0"))
        self.assertEqual(body.strip(), REQUEST.format(id="CHG-002", title="Old scope", ask="Drop the PDF.", decision="approved").strip())
        self.assertNotIn("## TL;DR", body)
        self.assertEqual(vault.parse_frontmatter(moved_rejected.read_text(encoding="utf-8"))[0]["status"], "dropped")
        code, lines = self.lint()
        self.assertEqual([line for line in lines if line.startswith("ERROR")], [])
        self.assertEqual(code, 0)
        self.assertIn("Every note is current.", run(self.root, "migrate")[1])

    def test_a_finished_request_with_no_stamp_is_stamped_as_the_version_before_changes(self):
        bare = note(self.root, "10-project/CHG-004-bare.md", f"type: change\nid: CHG-004\nstatus: {vault.SHIPPED}\nsummary: Bare.\ncreated: 2026-09-01",
                    REQUEST.format(id="CHG-004", title="Bare", ask="Old.", decision="approved"))
        run(self.root, "migrate")
        self.assertFalse(bare.exists())
        moved = self.root / "55-changes" / "CHG-004-bare" / "CHG-004-bare.md"
        self.assertEqual(vault.parse_frontmatter(moved.read_text(encoding="utf-8"))[0]["schema"], vault.UNSTAMPED_VERSION)
        self.assertFalse(any("CHG-004" in line for line in self.lint()[1] if line.startswith("ERROR")))


CLOSED_BODY = CHANGE_BODY + """
## Close
1. **What can the product do now?** List the missing objects, with counts.
2. **What must someone running it do differently?** Nothing.
3. **Who must be told, and what must be migrated?** The data team. Nothing to migrate.
"""


class ClosedVault(ChangeVault):
    """Helpers for a change whose close is applied, piece by piece."""

    CLOSED_PROPS = {
        "changes": '\n  - "[[validate.experience]]"', "ado": "[1001]", "owner": "Alex", "closed_on": "2026-12-10",
        "merged_by": "Alex Kim", "approved_by": "Jordan Lee",
    }

    def closed(self, drop: tuple[str, ...] = (), body: str = CLOSED_BODY, **override: str) -> None:
        props = {**self.CLOSED_PROPS, **override}
        extra = "\n".join(f"{k}: {val}" for k, val in props.items() if k not in drop)
        status = sorted(vault.CHANGE_CLOSED)[0]
        note(self.root, "55-changes/missing-objects/missing-objects.md",
             f'type: change\nschema: "2.7.0"\nstatus: {status}\nsummary: List missing objects.\ncreated: 2026-12-05\n{extra}', body)

    def verify_part(self, date: str = "2026-12-10") -> None:
        path = self.root / "45-capabilities/validate/validate.experience.md"
        path.write_text(path.read_text(encoding="utf-8").replace("created: 2026-12-10", f"verified: {date}\ncreated: 2026-12-10"), encoding="utf-8")

    def release(self) -> None:
        note(self.root, "55-changes/missing-objects/missing-objects-release.md",
             'type: release\nschema: "2.7.0"\nstatus: recorded\nsummary: Missing objects are listed.\nparent: "[[missing-objects]]"\ncreated: 2026-12-10')

    def errors(self) -> list[str]:
        return [line for line in self.lint()[1] if line.startswith("ERROR")]


class Closes(ClosedVault):
    """``vault-v3.close``: lint fails a closed change whose close was not applied."""

    def test_a_change_closed_with_every_check_met_lints_clean(self):
        self.closed()
        self.verify_part()
        self.release()
        self.task(1, sorted(vault.TASK_DONE)[0], "origin: plan\ncommit: a1b2c3")
        self.assertEqual(self.findings(), [])

    def test_each_missing_piece_of_the_close_is_an_error(self):
        cases = {
            "names the parts it altered": dict(drop=("changes",)),
            "verified never": dict(),
            "have no answer": dict(body=CHANGE_BODY + "\n## Close\n1. **What can the product do now?** \n"),
            "no release note": dict(),
            "no merged_by": dict(drop=("merged_by",)),
            "no approved_by": dict(drop=("approved_by",)),
            "task(s) still open": dict(),
        }
        for message, kwargs in cases.items():
            with self.subTest(rule=message):
                self.setUp()
                self.closed(**kwargs)
                if message != "verified never":
                    self.verify_part()
                if message != "no release note":
                    self.release()
                if message == "task(s) still open":
                    self.task(1, vault.TASK_DOING)
                found = self.errors()
                self.assertTrue(any(message in line for line in found), found)

    def test_a_part_verified_before_the_close_fails(self):
        self.closed()
        self.verify_part("2026-12-01")
        self.release()
        self.assertTrue(any("verified 2026-12-01, before closed_on 2026-12-10" in line for line in self.errors()))

    def test_a_change_with_no_code_needs_no_merged_by(self):
        self.closed(drop=("merged_by",), closes_by="approval")
        self.verify_part()
        self.release()
        self.assertEqual(self.errors(), [])

    def test_an_approver_who_is_the_author_is_a_warning(self):
        self.closed(approved_by="Alex Kim")
        self.verify_part()
        self.release()
        found = self.findings()
        self.assertTrue(any(line.startswith("WARN") and "approved by its own author" in line for line in found))
        self.assertEqual(self.lint()[0], 0)

    def test_vault_self_approval_requires_explicit_boolean_true(self):
        self.closed(owner='"[[stakeholders#Alex Kim]]"', approved_by="Alex Kim")
        self.verify_part()
        self.release()
        missing = object()
        for configured in (missing, False, None, "true", 1, True):
            with self.subTest(configured=configured):
                config = vault.read_vault_json(self.root)
                if configured is missing:
                    config.pop("allowSelfApproval", None)
                else:
                    config["allowSelfApproval"] = configured
                vault.save_vault_json(self.root, config)
                found = self.findings()
                self.assertEqual(any("approved by its own author" in line for line in found), configured is not True)

    def test_self_approval_matches_linked_owners_and_approvers(self):
        self.verify_part()
        self.release()
        heading_link = '"[[stakeholders#Alex Kim]]"'
        for owner, approver in (
            (heading_link, heading_link),
            ("Alex Kim", heading_link),
            ('"[[Alex Kim]]"', "Alex Kim"),
            ('"[[people/Alex Kim|Alex Kim]]"', "Alex Kim"),
            (heading_link, "Alex Kim"),
        ):
            with self.subTest(owner=owner, approver=approver):
                self.closed(owner=owner, approved_by=approver)
                self.assertTrue(any("approved by its own author" in line for line in self.findings()))

    def test_self_approval_permission_does_not_record_an_approval(self):
        config = vault.read_vault_json(self.root)
        config["allowSelfApproval"] = True
        vault.save_vault_json(self.root, config)
        self.closed(owner="Alex Kim", drop=("approved_by",))
        self.verify_part()
        self.release()
        self.assertTrue(any("no approved_by" in line for line in self.errors()))

    def test_a_short_name_does_not_match_a_longer_one(self):
        for owner, approver, warned in (("Ana", "Anabel Cruz", False), ("Ana", "Ana Cruz", True), ("Ana Cruz", "Ana", True)):
            with self.subTest(owner=owner, approver=approver):
                self.setUp()
                self.closed(owner=owner, approved_by=approver)
                self.verify_part()
                self.release()
                self.assertEqual(any("approved by its own author" in line for line in self.findings()), warned)

    def test_a_change_closed_under_2_6_0_reopens_migrates_and_closes(self):
        self.closed()
        path = self.root / "55-changes/missing-objects/missing-objects.md"
        text = path.read_text(encoding="utf-8").replace('schema: "2.7.0"', 'schema: "2.6.0"')
        path.write_text(text.replace(f"status: {sorted(vault.CHANGE_CLOSED)[0]}", "status: in-progress"), encoding="utf-8")
        self.assertEqual(run(self.root, "migrate")[0], 0)
        self.assertIn(f'schema: "{vault.TEMPLATE_VERSION["change"]}"', path.read_text(encoding="utf-8"))

    def test_a_release_names_its_change(self):
        note(self.root, "55-changes/stray/stray-release.md",
             'type: release\nschema: "2.7.0"\nstatus: recorded\nsummary: Stray.\nparent: "[[validate]]"\ncreated: 2026-12-10')
        self.assertTrue(any("a release note names its change" in line for line in self.errors()))

    def test_a_change_closed_before_the_close_existed_still_fails_the_old_rule(self):
        self.closed()
        path = self.root / "55-changes/missing-objects/missing-objects.md"
        path.write_text(path.read_text(encoding="utf-8").replace('schema: "2.7.0"', 'schema: "2.6.0"'), encoding="utf-8")
        found = self.errors()
        self.assertTrue(any("only through its close" in line for line in found))
        self.assertFalse(any("no release note" in line for line in found))


class AnyChangeCanClose(ClosedVault):
    """keep-it-simple: from 2.9.0 a change may name any note it alters, or none, and close either way."""

    NOW = vault.TEMPLATE_VERSION["change"]

    def bare_change(self, status: str, changes: str = "changes: []") -> None:
        props = {**self.CLOSED_PROPS, "changes": changes.removeprefix("changes:")}
        extra = "\n".join(
            f"{k}: {v}"
            for k, v in props.items()
            if status in vault.CHANGE_CLOSED or k in ("changes", "ado")
        )
        note(
            self.root,
            "55-changes/missing-objects/missing-objects.md",
            f'type: change\nschema: "{self.NOW}"\nstatus: {status}\nsummary: Fix a spelling.\ncreated: 2026-12-05\n{extra}',
            CLOSED_BODY,
        )

    def test_an_open_change_that_names_nothing_is_not_warned_about(self):
        self.bare_change("ready")
        self.assertFalse([line for line in self.findings() if "names no part" in line])

    def test_a_closed_change_that_names_nothing_closes(self):
        self.bare_change(sorted(vault.CHANGE_CLOSED)[0])
        self.release()
        self.assertEqual(self.errors(), [])

    def test_a_change_named_on_a_requirement_needs_no_verified_date(self):
        note(
            self.root,
            "30-requirements/REQ-009-fast.md",
            "type: requirement\nid: REQ-009\nstatus: accepted\nsummary: Fast.\nkind: non-functional\ncreated: 2026-12-01",
        )
        self.bare_change(
            sorted(vault.CHANGE_CLOSED)[0], 'changes:\n  - "[[REQ-009-fast]]"'
        )
        self.release()
        self.assertFalse(
            [line for line in self.errors() if "verified" in line], self.errors()
        )

    def test_an_older_change_keeps_the_rule_it_was_stamped_under(self):
        """ADR-020: a closed change stamped before 2.9.0 still had to name its parts."""
        self.closed(drop=("changes",))
        self.release()
        self.assertTrue(
            any("names the parts it altered" in line for line in self.errors())
        )

    def test_the_close_check_asks_which_notes_changed(self):
        self.bare_change("in-progress")
        out = run(self.root, "close", "missing-objects", "--check")[1]
        self.assertIn(
            'alters | no note named | ask which notes the change altered; "none" is an answer',
            out,
        )

    def named(self, *notes: str) -> None:
        listed = "".join(f'\n  - "[[{n}]]"' for n in notes)
        self.bare_change(sorted(vault.CHANGE_CLOSED)[0], f"changes:{listed}")
        self.release()

    def test_a_design_part_or_a_principle_needs_no_verified_date(self):
        """A design part is ``type: part`` too; only one whose hub is a capability is stamped."""
        self.design()
        note(
            self.root,
            "50-designs/big-thing/big-thing.api.md",
            'type: part\nstatus: draft\nsummary: The API.\nparent: "[[big-thing]]"\ncreated: 2026-12-02\ntags: [area/vault]',
        )
        note(
            self.root,
            "40-principles/be-kind.md",
            "type: principle\ndomain: engineering\nstatus: accepted\nsummary: Be kind.\ncreated: 2026-12-01",
        )
        self.named("big-thing.api", "be-kind")
        self.assertFalse(
            [line for line in self.errors() if "verified" in line], self.errors()
        )

    def test_a_capability_part_still_needs_its_verified_date(self):
        self.named("validate.experience")
        self.assertTrue(
            any(
                "[[validate.experience]] verified never" in line
                for line in self.errors()
            )
        )

    def test_the_close_check_names_a_note_by_its_type_and_a_capability_part_by_its_date(
        self,
    ):
        note(
            self.root,
            "40-principles/be-kind.md",
            "type: principle\ndomain: engineering\nstatus: accepted\nsummary: Be kind.\ncreated: 2026-12-01",
        )
        self.bare_change(
            "in-progress", 'changes:\n  - "[[be-kind]]"\n  - "[[validate.experience]]"'
        )
        out = run(self.root, "close", "missing-objects", "--check")[1]
        self.assertIn("alters | be-kind | principle | owner -", out)
        self.assertIn("alters | validate.experience | verified never | owner -", out)


class CloseCommand(ClosedVault):
    """``vault.py close``: the script's half of the close. It never reads git or ADO."""

    def test_check_lists_parts_dependencies_and_a_close_that_got_there_first(self):
        self.change(status="in-progress", extra='changes:\n  - "[[validate.experience]]"\ndepends_on:\n  - "[[validate]]"\nado: [1001]')
        status = sorted(vault.CHANGE_CLOSED)[0]
        note(self.root, "55-changes/actionable-skips/actionable-skips.md",
             f'type: change\nschema: "2.7.0"\nstatus: {status}\nsummary: Skips say what to do.\ncreated: 2026-12-01\nclosed_on: 2026-12-11\nchanges:\n  - "[[validate.experience]]"')
        code, out, _ = run(self.root, "close", "missing-objects", "--check")
        self.assertEqual(code, 0)
        self.assertIn("alters | validate.experience | verified never | owner -", out)
        self.assertIn("closed since | actionable-skips | closed_on 2026-12-11 | altered validate.experience", out)
        self.assertIn("relies on | validate | capability | draft", out)

    def test_pending_lists_open_agreed_changes_and_not_closed_ones(self):
        self.change(status="ready")
        status = sorted(vault.CHANGE_CLOSED)[0]
        note(self.root, "55-changes/old/old.md", f'type: change\nschema: "2.7.0"\nstatus: {status}\nsummary: Old.\ncreated: 2026-12-01')
        out = run(self.root, "close", "--pending")[1]
        self.assertIn("missing-objects | ready |", out)
        self.assertNotIn("old |", out)

    def test_release_writes_the_three_answers_and_lints_clean(self):
        self.closed()
        self.verify_part()
        code, out, _ = run(self.root, "close", "missing-objects", "--release", "--today", "2026-12-10")
        self.assertEqual(code, 0, out)
        text = (self.root / "55-changes/missing-objects/missing-objects-release.md").read_text(encoding="utf-8")
        self.assertIn("## What can the product do now?\nList the missing objects, with counts.", text)
        self.assertIn("## What must someone running it do differently?\nNothing.", text)
        self.assertIn('parent: "[[missing-objects]]"', text)
        self.assertEqual(self.findings(), [])
        self.assertEqual(run(self.root, "close", "missing-objects", "--release")[0], 1)  # never edited

    def test_release_keeps_a_backslash_in_the_summary(self):
        self.closed(body=CHANGE_BODY + "\n## Close\n1. **What can the product do now?** Reads C:\\source.\n"
                    "2. **What must someone running it do differently?** Nothing.\n"
                    "3. **Who must be told, and what must be migrated?** Nobody.\n")
        self.assertEqual(run(self.root, "close", "missing-objects", "--release", "--today", "2026-12-10")[0], 0)
        text = (self.root / "55-changes/missing-objects/missing-objects-release.md").read_text(encoding="utf-8")
        self.assertIn('summary: "Reads C:\\\\source."', text)

    def test_release_refuses_when_an_answer_is_missing(self):
        self.closed(body=CHANGE_BODY + "\n## Close\n1. **What can the product do now?** Lists them.\n2. **What must someone running it do differently?** \n")
        code, _, err = run(self.root, "close", "missing-objects", "--release")
        self.assertEqual(code, 1)
        self.assertIn("What must someone running it do differently?", err)
        self.assertFalse((self.root / "55-changes/missing-objects/missing-objects-release.md").exists())


class RulesByStamp(TempVault):
    """ADR-020: each rule applies only to notes stamped at or above the version that added it."""

    def test_a_note_stamped_before_a_rule_is_not_checked_by_it(self):
        rules = dict(vault.RULES)
        self.addCleanup(lambda: (vault.RULES.clear(), vault.RULES.update(rules)))
        vault.RULES["summary-length"] = {"level": "warning", "since": "9.0.0"}
        long = " ".join(["word"] * 40)
        note(self.root, "70-research/old.md", f'type: research\nschema: "2.5.0"\nstatus: draft\nsummary: {long}\ncreated: 2026-12-10')
        self.assertFalse(any("old.md: summary" in line for line in self.lint()[1]))
        vault.RULES["summary-length"] = {"level": "warning", "since": "2.0.0"}
        self.assertTrue(any("old.md: summary" in line for line in self.lint()[1]))

    def test_a_rule_with_until_stops_at_that_version(self):
        rules = dict(vault.RULES)
        self.addCleanup(lambda: (vault.RULES.clear(), vault.RULES.update(rules)))
        vault.RULES["summary-length"] = {"level": "warning", "since": "2.0.0", "until": "2.6.0"}
        long = " ".join(["word"] * 40)
        note(self.root, "70-research/old.md", f'type: research\nschema: "2.5.0"\nstatus: draft\nsummary: {long}\ncreated: 2026-12-10')
        note(self.root, "70-research/new.md", f'type: research\nschema: "2.6.0"\nstatus: draft\nsummary: {long}\ncreated: 2026-12-10')
        lines = self.lint()[1]
        self.assertTrue(any("old.md: summary" in line for line in lines))
        self.assertFalse(any("new.md: summary" in line for line in lines))

    def test_a_note_with_no_stamp_is_judged_as_the_unstamped_version(self):
        note(self.root, "70-research/bare.md", "type: research\nstatus: draft\ncreated: 2026-12-10")
        self.assertIn("ERROR 70-research/bare.md: missing summary", self.lint()[1])


class Migrate(TempVault):
    """``migrate`` (ADR-018): old notes reach their template's shape and carry its stamp."""

    def setUp(self):
        super().setUp()
        self.design("big-thing", "accepted")
        self.part = note(self.root, "50-designs/big-thing/big-thing.one.md",
                         'type: part\nstatus: draft\nsummary: A part.\nparent: "[[big-thing]]"\ncreated: 2026-12-02')
        self.stamped = note(self.root, "70-research/fresh.md",
                            f'type: research\nschema: "{vault.TEMPLATE_VERSION["research"]}"\nstatus: draft\nsummary: New.\ncreated: 2026-12-09')

    def snapshot(self) -> dict[Path, bytes]:
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_a_finished_note_keeps_its_stamp_and_is_not_listed_as_stale(self):
        """ADR-020: a finished note met the rules of its day; it is never brought forward."""
        finished = vault.SHIPPED
        done = note(self.root, "70-research/old-audit.md", f'type: research\nschema: "2.4.0"\nstatus: {finished}\nsummary: Old.\ncreated: 2026-11-01')
        before = done.read_bytes()
        out = run(self.root, "migrate")[1]
        self.assertNotIn("old-audit", out)
        self.assertIn("1 finished note(s) keep their stamp.", out)
        self.assertEqual(done.read_bytes(), before)
        self.assertNotIn("old-audit | research | done | old template", run(self.root, "stale")[1].replace(finished, "done"))

    def test_a_dry_run_lists_each_old_note_and_changes_nothing(self):
        before = self.snapshot()
        code, out, _ = run(self.root, "migrate", "--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(before, self.snapshot())
        want = vault.TEMPLATE_VERSION["part"]
        self.assertIn(f"[DRY] would migrate 50-designs/big-thing/big-thing.one.md: no stamp -> {want} (adds verified)", out)
        self.assertIn("50-designs/big-thing/big-thing.md: no stamp", out)
        self.assertNotIn("fresh.md", out)  # already current
        self.assertNotIn("20-lexicon/universal", out)  # managed: the plugin stamps it
        self.assertTrue(out.rstrip().endswith("2 note(s) would be migrated."))

    def test_the_run_stamps_each_note_adds_the_new_properties_and_lints_clean(self):
        code, out, _ = run(self.root, "migrate")
        self.assertEqual(code, 0, out)
        props = vault.parse_frontmatter(self.part.read_text(encoding="utf-8"))[0]
        self.assertEqual(props["schema"], vault.TEMPLATE_VERSION["part"])
        self.assertEqual(props["verified"], [])
        self.assertEqual(props["summary"], "A part.")  # everything else is kept
        self.assertEqual(run(self.root, "migrate")[1].strip(), "Every note is current.")
        code, lines = self.lint()
        self.assertEqual(code, 0, lines)

    def test_a_vault_from_2_13_1_gets_the_new_properties_left_empty(self):
        """2.14.0: ``repo`` on a change, ``projects`` on a rule or a design, ``built_with`` on a task."""
        config = vault.read_vault_json(self.root)
        config["schemaVersion"] = "2.13.1"
        vault.save_vault_json(self.root, config)
        old = {
            "55-changes/new-column/new-column.md": ("change", "2.12.0", "ready", "repo", []),
            "55-changes/new-column/tasks/new-column.t1-step.md": ("task", "2.11.0", "todo", "built_with", []),
            "30-requirements/REQ-001-fast.md": ("requirement", "2.5.0", "accepted", "projects", []),
            "40-principles/plain-words.md": ("principle", "2.5.0", "accepted", "projects", []),
            "50-designs/report/report.md": ("design", "2.13.0", "accepted", "projects", []),
            "60-decisions/ADR-001-one-file.md": ("decision", "2.10.0", "accepted", "projects", []),
        }
        for rel, (kind, stamp, status, _, _) in old.items():
            extra = '\nparent: "[[new-column]]"\norder: 1\norigin: plan' if kind == "task" else ""
            note(self.root, rel, f'type: {kind}\nschema: "{stamp}"\nstatus: {status}\nsummary: S.\ncreated: 2026-12-10{extra}')
        run(self.root, "update")
        dry = run(self.root, "migrate", "--dry-run")[1]
        run(self.root, "migrate")
        for rel, (_, stamp, _, key, empty) in old.items():
            with self.subTest(note=rel):
                self.assertIn(f"{rel}: {stamp} -> 2.14.0 (", dry)
                props = vault.parse_frontmatter((self.root / rel).read_text(encoding="utf-8"))[0]
                self.assertEqual((props["schema"], props[key]), ("2.14.0", empty))

    def test_a_windows_note_keeps_its_line_endings_and_bom(self):
        crlf = self.part.read_text(encoding="utf-8").replace("\n", "\r\n")
        self.part.write_bytes(b"\xef\xbb\xbf" + crlf.encode("utf-8"))
        run(self.root, "migrate")
        raw = self.part.read_bytes()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
        self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"))  # every line still ends in CRLF
        self.assertIn(b'schema: "', raw)
        other = self.root / "50-designs" / "big-thing" / "big-thing.md"
        self.assertNotIn(b"\r\n", other.read_bytes())  # an LF note stays LF

    def test_a_note_stamped_with_an_older_version_is_brought_forward(self):
        text = self.part.read_text(encoding="utf-8").replace("type: part\n", 'type: part\nschema: "2.4.0"\n')
        self.part.write_text(text, encoding="utf-8")
        out = run(self.root, "migrate")[1]
        self.assertIn("big-thing.one.md: 2.4.0 -> ", out)
        self.assertEqual(self.part.read_text(encoding="utf-8").count("schema:"), 1)

    def test_the_stale_report_names_an_old_stamp_and_counts_the_unstamped_once(self):
        text = self.part.read_text(encoding="utf-8").replace("type: part\n", 'type: part\nschema: "2.4.0"\n')
        self.part.write_text(text, encoding="utf-8")
        out = run(self.root, "stale")[1]
        self.assertIn("big-thing.one | part | draft | old template | made from the 2.4.0 template;", out)
        self.assertIn("1 note(s) have no schema stamp | run vault.py migrate --dry-run, then vault.py migrate", out)
        run(self.root, "migrate")
        out = run(self.root, "stale")[1]
        self.assertNotIn("old template", out)
        self.assertNotIn("no schema stamp", out)

    def test_every_template_and_universal_term_carries_its_type_stamp(self):
        managed = ASSETS / "managed"
        for path in [*(managed / "_meta" / "templates").glob("*.md"), *(managed / "20-lexicon" / "universal").glob("*.md")]:
            props = vault.parse_frontmatter(path.read_text(encoding="utf-8"))[0]
            with self.subTest(note=path.name):
                self.assertEqual(props.get("schema"), vault.TEMPLATE_VERSION.get(props["type"]))

    def test_each_step_is_for_a_known_type_and_a_shipped_version(self):
        for version, kind, step in vault.MIGRATIONS:
            with self.subTest(step=step.__doc__):
                self.assertIn(kind, vault.TEMPLATE_VERSION)
                self.assertLessEqual(vault.version_tuple(version), vault.version_tuple(vault.TEMPLATE_VERSION[kind]))
                self.assertTrue(step.__doc__)


class AnswersAndHistory(TempVault):
    """From 2.14.0 an answer keeps a marker until a person checks it, and a History section costs no words."""

    TERM = 'type: term\nschema: "2.5.0"\nstatus: accepted\nsummary: A word.\ncreated: 2026-12-10'

    def findings(self) -> list[str]:
        return [line for line in self.lint()[1] if line.startswith(("ERROR", "WARN"))]

    def test_answers_to_check_are_counted_apart_from_open_comments(self):
        note(self.root, "20-lexicon/lot.md", self.TERM, "One. %% QUESTION: Why? %%\n\nTwo. %% ANSWERED: H01 %%\n\nThree. %% It is ANSWERED already %%\n")
        found = self.findings()
        self.assertEqual(len(found), 2, found)
        self.assertTrue(any("lot.md: 1 answer(s) to check" in line for line in found), found)
        self.assertTrue(any("lot.md: 2 unprocessed review comment(s)" in line for line in found), found)

    def test_a_checked_answer_leaves_no_finding(self):
        note(self.root, "20-lexicon/lot.md", self.TERM, "One. %%ANSWERED: H01%%\n")
        self.assertEqual(len(self.findings()), 1)
        note(self.root, "20-lexicon/lot.md", self.TERM, "One.\n")
        self.assertEqual(self.findings(), [])

    def test_history_does_not_count_toward_the_word_budget(self):
        budget = vault.WORD_BUDGET["term"]
        rows = "".join(f"| H{i:02} | 2026-12-10 | {'word ' * 30}| A question | Alex |\n" for i in range(1, 11))
        history = f"\n## History\n\n| ID | Date | Change | Why | Who |\n|---|---|---|---|---|\n{rows}"
        note(self.root, "20-lexicon/lot.md", self.TERM, "word " * budget + "\n" + history)
        self.assertEqual(self.findings(), [])
        note(self.root, "20-lexicon/lot.md", self.TERM, "word " * budget + "\n" + history + "\n## After\n\nwords\n")  # text after it still counts
        self.assertTrue(any("(budget 200)" in line for line in self.findings()))


class ReviewVault(TempVault):
    """Helpers for a vault whose notes are under review."""

    FOLDERS = {name: folder for name, folder in vault.TYPE_FOLDER.items() if name not in {"design", "part", "log"}}

    def of_type(self, kind: str, name: str, body: str = "Body.\n", status: str = "proposed", **props: object) -> Path:
        extra = "".join(f"\n{k}: {v}" for k, v in {"owner": "Alex Kim", **props}.items())
        return note(self.root, f"{self.FOLDERS[kind]}/{name}.md", f"type: {kind}\nstatus: {status}\nsummary: S.\ncreated: 2026-12-10{extra}", body)

    def big_design(self, body: str = "Body.\n", rows: str = "", **props: str) -> None:
        head = "status: proposed\nsummary: S.\ncreated: 2026-12-10\nowner: Alex Kim"
        note(self.root, "50-designs/board/board.md", f"type: design\n{head}", body)
        note(self.root, "50-designs/board/board.rows.md", f'type: part\n{head}\nparent: "[[board]]"', body)
        note(self.root, "50-designs/board/board.log.md", 'type: log\nparent: "[[board]]"', f"# Log\n\n| ID | Date | Change | Why | Who |\n|---|---|---|---|---|\n{rows}")

    def json_of(self, *argv: str) -> dict:
        return json.loads(run(self.root, *argv, "--json")[1])


class CommentsCommand(ReviewVault):
    """``comments``: what is open in one note, and where the answer is recorded."""

    BODY = "# A\n\n## Need\nText. %% QUESTION: Why `%%` here? %%\n\n### Detail\n%% make it\nshorter %%\n\n```text\n%% REVIEW: in code %%\n```\n\nDone. %% ANSWERED: H02 %%\n"

    def test_it_lists_each_comment_and_answer_with_its_place(self):
        path = self.of_type("requirement", "REQ-001-fast", self.BODY)
        found = self.json_of("comments", "REQ-001-fast")
        lines = path.read_text(encoding="utf-8").splitlines()
        self.assertEqual([(c["kind"], c["text"], c["section"]) for c in found["comments"]], [("QUESTION", "Why `%%` here?", "Need"), ("REVIEW", "make it shorter", "Detail")])
        self.assertEqual([(c["record"], c["section"]) for c in found["answers"]], [("H02", "Detail")])
        for c, words in zip([*found["comments"], *found["answers"]], ("QUESTION", "make it", "ANSWERED")):
            self.assertIn(words, lines[c["line"] - 1])
        out = run(self.root, "comments", "REQ-001-fast")[1]
        self.assertIn("2 open comment(s), 1 answer(s) to check", out)
        self.assertIn("record: [[REQ-001-fast]], section History, next H01", out)

    def test_lint_counts_the_same_comments_in_each_type(self):
        for kind in ("requirement", "principle", "term", "risk", "research", "runbook", "project"):
            with self.subTest(kind=kind):
                self.of_type(kind, f"a-{kind}", self.BODY)
                found = self.json_of("comments", f"a-{kind}")
                text = "\n".join(self.lint()[1])
                self.assertIn(f"a-{kind}.md: {len(found['comments'])} unprocessed review comment(s)", text)
                self.assertIn(f"a-{kind}.md: {len(found['answers'])} answer(s) to check", text)

    def test_code_marks_hide_no_comment_and_every_example_is_code(self):
        real, example = "%% REVIEW: real %%", "%% REVIEW: example %%"
        for body in (
            f"Type ``` to open a fence.\n\n{real}\n\nClose it with ``` again.\n",
            "Write ``a ` b`` then %% REVIEW: real, uses `x` %% and `y`.\n",
            f"A \\` mark. {real} And another \\` mark.\n",
            f"One ` here.\n{real}\nOne ` there.\n",
            f"~~~\n{example}\n```\n{example}\n~~~\n{real}\n",
            f"````text\n```\n{example}\n```\n{example}\n````\n{real}\n",
            f"```\n{example}\n``` not a close\n{example}\n```  \n{real}\n",
            f"> ```\n> {example}\n\n{real}\n\n```\n{example}\n```\n",
            f"- ```\n  {example}\n\n{real}\n\n```\n{example}\n```\n",
            f"1. Step\n\n    ```bash\n    {example}\n    ```\n\n{real}\n",
            f"    ``` text\n\n{real}\n\n    ``` text\n",
            f"{real}\n\n```\n{example}\n",
            f"Use `{example}` or ``{example}`` like this. {real}\n",
        ):
            with self.subTest(body=body):
                self.of_type("term", "lot", body)
                found = self.json_of("comments", "lot")["comments"]
                self.assertEqual([c["text"][:4] for c in found], ["real"])
                self.assertIn("lot.md: 1 unprocessed review comment(s)", "\n".join(self.lint()[1]))
                self.assertEqual(run(self.root, "gate", "lot", "--to", "accepted")[0], 1)

    def test_an_old_kind_is_a_review_that_keeps_its_word(self):
        self.of_type("term", "lot", "%% ACCEPT %%\n\n%% DECISION: use lots %%\n")
        self.assertEqual([(c["kind"], c["text"]) for c in self.json_of("comments", "lot")["comments"]], [("REVIEW", "ACCEPT"), ("REVIEW", "DECISION: use lots")])

    def test_a_design_and_its_part_use_the_log(self):
        self.big_design(rows="| R09 | 2026-12-10 | A | B | C |\n| R10 | 2026-12-10 | A | B | C |\n")
        for name in ("board", "board.rows"):
            self.assertEqual(self.json_of("comments", name)["record"], {"note": "board.log", "section": "", "next": "R11"})

    def test_history_and_a_decision_log_are_found(self):
        self.of_type("term", "lot", "Text.\n\n## History\n\n| ID | Date | Change | Why | Who |\n|---|---|---|---|---|\n| H03 | d | c | w | A |\n")
        self.assertEqual(self.json_of("comments", "lot")["record"], {"note": "lot", "section": "History", "next": "H04"})
        self.of_type("decision", "ADR-001-a", "Text.\n\n## Decision log\n\n| Date | Change | Who |\n|---|---|---|\n")
        self.assertEqual(self.json_of("comments", "ADR-001-a")["record"]["section"], "Decision log")
        self.of_type("decision", "ADR-002-b")
        self.assertEqual(self.json_of("comments", "ADR-002-b")["record"]["section"], "History")

    def test_a_shared_term_is_managed(self):
        path = next((self.root / "20-lexicon" / "universal").glob("*.md"))
        path.write_text(path.read_text(encoding="utf-8") + "\n%% QUESTION: Why? %%\n", encoding="utf-8")
        self.assertTrue(self.json_of("comments", path.stem)["managed"])
        self.assertIn("Answer nothing here", run(self.root, "comments", path.stem)[1])

    def test_the_version_changes_when_someone_saves_the_note(self):
        path = self.of_type("term", "lot")
        before = self.json_of("comments", "lot")["version"]
        self.assertEqual(self.json_of("comments", "lot")["version"], before)
        path.write_text(path.read_text(encoding="utf-8") + "\nMore.\n", encoding="utf-8")
        self.assertNotEqual(self.json_of("comments", "lot")["version"], before)

    def test_windows_line_ends_give_the_same_lines(self):
        path = self.of_type("term", "lot", self.BODY)
        before = self.json_of("comments", "lot")
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        after = self.json_of("comments", "lot")
        self.assertEqual((after["comments"], after["answers"]), (before["comments"], before["answers"]))

    def test_an_unclosed_comment_is_said(self):
        self.of_type("term", "lot", "%% QUESTION: Why?\n\nText.\n")
        self.assertIn("unclosed:", run(self.root, "comments", "lot")[1])

    def test_it_refuses_a_log_and_an_unknown_note(self):
        self.big_design()
        self.assertEqual(run(self.root, "comments", "board.log")[0], 2)
        self.assertEqual(run(self.root, "comments", "nothing")[0], 2)


class GateCommand(ReviewVault):
    """``gate``: the checks before a status change, and who may overrule them."""

    def results(self, name: str, to: str = "accepted") -> dict[str, str]:
        return {c["id"]: c["result"] for c in self.json_of("gate", name, "--to", to)["checks"]}

    def test_every_note_needs_a_summary_and_an_owner_to_be_proposed(self):
        self.of_type("requirement", "REQ-001-a", status="draft")
        self.assertEqual(self.results("REQ-001-a", "proposed"), {"summary": "pass", "owner": "pass"})
        note(self.root, "30-requirements/REQ-002-b.md", "type: requirement\nstatus: draft\nsummary:\nowner:\ncreated: 2026-12-10")
        self.assertEqual(self.results("REQ-002-b", "proposed"), {"summary": "fail", "owner": "fail"})
        self.assertEqual(run(self.root, "gate", "REQ-002-b", "--to", "proposed")[0], 1)
        note(self.root, "20-lexicon/lot.md", "type: term\nstatus: draft\nsummary: S.\ncreated: 2026-12-10")
        self.assertEqual(self.results("lot", "proposed"), {"summary": "pass"})  # a term has no owner

    def test_an_open_comment_or_an_unchecked_answer_stops_every_type(self):
        for kind in ("requirement", "principle", "term", "risk", "research", "runbook", "project", "decision"):
            with self.subTest(kind=kind):
                self.of_type(kind, f"a-{kind}", "%% QUESTION: Why? %%\n")
                found = self.results(f"a-{kind}")
                self.assertEqual((found["comments"], found["answers"], found["losses"]), ("fail", "pass", "ask"))
                self.of_type(kind, f"a-{kind}", "Text. %% ANSWERED: H01 %%\n")
                found = self.results(f"a-{kind}")
                self.assertEqual((found["comments"], found["answers"]), ("pass", "fail"))

    def test_a_design_keeps_the_checks_it_had(self):
        self.big_design("## Open questions\n- [x] Old?\n- [ ] Who? Owner: [[stakeholders#Alex]]\n")
        self.assertEqual(self.results("board")["open-questions"], "pass")
        self.big_design("## Open questions\n- [ ] Who sets the order?\n- [ ] \n")
        found = {c["id"]: c for c in self.json_of("gate", "board", "--to", "accepted")["checks"]}
        self.assertEqual((found["open-questions"]["result"], found["facts"]["result"]), ("ask", "ask"))
        self.assertIn("Who sets the order?", found["open-questions"]["text"])
        self.assertEqual([k for k, c in found.items() if not c["overrule"]], ["open-questions", "losses", "facts"])

    def test_open_questions_are_seen_in_any_layout(self):
        for text, result in (
            ("- Which unit goes first?\n- Who pays?", "ask"), ("1. Which unit goes first?", "ask"), ("- [ ] Who is the product owner of exports?", "ask"),
            ("| Question | Owner |\n|---|---|\n| Who pays? | |", "ask"), ("Which unit goes first?", "ask"), ("- [ ] One? Owner: Alex\n- Two?", "ask"),
            ("- [ ] Who pays?\n  - Owner: [[stakeholders#Alex]]", "pass"), ("- Who pays? (owner Alex)", "pass"), ("- [ ] Who pays? **Owner:** Alex", "pass"),
            ("- [x] Who pays?\n- [ ]", "pass"), ("None.", "pass"), ("", "pass"),
        ):
            with self.subTest(text=text):
                self.big_design(f"## Open questions\n{text}\n\n## Log\n[[board.log]]\n")
                self.assertEqual(self.results("board")["open-questions"], result)

    def test_a_design_answers_for_the_comments_in_its_parts(self):
        self.big_design()
        self.assertEqual(run(self.root, "gate", "board", "--to", "accepted")[0], 0)
        part = self.root / "50-designs/board/board.rows.md"
        clean = part.read_text(encoding="utf-8")
        for words, failed, told in (("%% QUESTION: phones? %%", "comments", "1 open comment(s): 1 in [[board.rows]]"), ("%% ANSWERED: R02 %%", "answers", "1 in [[board.rows]]"), ("%% QUESTION: phones?", "comments", "no partner in board.rows")):
            with self.subTest(words=words):
                part.write_text(clean + words + "\n", encoding="utf-8")
                code, out, _ = run(self.root, "gate", "board", "--to", "accepted")
                self.assertEqual((code, self.results("board")[failed]), (1, "fail"))
                self.assertIn(told, out)
        part.write_text(clean.replace("status: proposed", "status: dropped") + "%% QUESTION: phones? %%\n", encoding="utf-8")
        self.assertEqual(self.results("board")["comments"], "pass")

    def test_done_before_accepted_needs_every_check(self):
        for status in ("draft", "proposed", "parked"):
            self.of_type("requirement", "REQ-001-a", "%% QUESTION: Why? %%\n", status=status)
            self.assertEqual(self.results("REQ-001-a", "done"), self.results("REQ-001-a"))
            self.assertEqual(run(self.root, "gate", "REQ-001-a", "--to", "done")[0], 1)
        self.of_type("requirement", "REQ-001-a", status="accepted")
        self.assertEqual(self.results("REQ-001-a", "done"), {})

    def test_an_unknown_type_is_refused(self):
        for kind in ("requirment", ""):
            note(self.root, "30-requirements/REQ-001-a.md", f"type: {kind}\nstatus: proposed\nsummary: S.\nowner: Alex\ncreated: 2026-12-10")
            code, _, err = run(self.root, "gate", "REQ-001-a", "--to", "accepted")
            self.assertEqual(code, 2)
            self.assertIn("which the schema does not list", err)

    def test_the_version_is_the_one_that_comments_prints(self):
        self.of_type("requirement", "REQ-001-a")
        version = self.json_of("comments", "REQ-001-a")["version"]
        self.assertEqual(self.json_of("gate", "REQ-001-a", "--to", "accepted")["version"], version)
        self.assertIn(f"Version {version}.", run(self.root, "gate", "REQ-001-a", "--to", "parked")[1])

    def test_a_decision_names_what_it_replaces(self):
        self.of_type("decision", "ADR-001-a", status="accepted")
        self.of_type("decision", "ADR-002-b", supersedes='["[[ADR-001-a]]"]')
        self.assertIn("mark [[ADR-001-a]] as superseded", run(self.root, "gate", "ADR-002-b", "--to", "accepted")[1])
        self.assertEqual(self.results("ADR-001-a", "superseded"), {"replaced-by": "pass"})
        self.assertEqual(self.results("ADR-002-b", "superseded"), {"replaced-by": "ask"})

    def test_a_section_must_say_more_than_its_template(self):
        for kind, key, heading, text in (
            ("requirement", "fit-criterion", "Fit criterion", "2 seconds or less."), ("principle", "rule", "Rule", "Say it once."),
            ("principle", "check", "Check", "Read it aloud."), ("research", "findings", "Findings", "### One\nIt works. Confidence: verified."),
        ):
            template = (self.root / f"_meta/templates/{kind}.md").read_text(encoding="utf-8").split("---\n", 2)[2]
            for body, result in ((f"## {heading}\n{text}\n", "ask"), (f"## {heading}\n\n## Next\nText.\n", "fail"), ("Text.\n", "fail"), (template, "fail")):
                with self.subTest(kind=kind, body=body[:30]):
                    self.of_type(kind, f"a-{kind}", body)
                    self.assertEqual(self.results(f"a-{kind}")[key], result)
        self.of_type("requirement", "REQ-001-a", "Text.\n")
        code, out, _ = run(self.root, "gate", "REQ-001-a", "--to", "accepted")
        self.assertEqual(code, 1)
        self.assertIn("fail | fit-criterion | 'Fit criterion' is empty | may be overruled, with a reason", out)

    def test_a_term_has_one_meaning_in_its_context(self):
        self.of_type("term", "stage (deploy)", context="deploy", aliases="[step]")
        for name, context, aliases, result in (
            ("stage", "", "[]", "pass"), ("stage (build)", "build", "[step]", "pass"), ("stage (release)", "Deploy", "[]", "fail"), ("rollout", "deploy", "[Step]", "fail"),
        ):
            with self.subTest(name=name):
                path = self.of_type("term", name, context=context, aliases=aliases)
                self.assertEqual(self.results(name)["one-meaning"], result)
                path.unlink()

    def test_a_risk_is_filled_in(self):
        self.of_type("risk", "RISK-001-a", "**Response:** reduce: retry three times.\n", likelihood="low", impact="high")
        found = self.results("RISK-001-a")
        self.assertEqual([found[k] for k in ("likelihood", "impact", "response")], ["pass"] * 3)
        for body, result in (("**Response:**\nReduce: retry.\n\n**Trigger:** An alert.\n", "pass"), ("**Response:**\n\n**Trigger:** An alert.\n", "fail"), ("**Response**:\n\n- Reduce.\n", "pass")):
            self.of_type("risk", "RISK-001-a", body)
            self.assertEqual(self.results("RISK-001-a")["response"], result)
        self.of_type("risk", "RISK-001-a", "**Response:** avoid | reduce | transfer | accept — and how.\n", likelihood="maybe")
        found = self.results("RISK-001-a")
        self.assertEqual([found[k] for k in ("likelihood", "impact", "response")], ["fail"] * 3)

    def test_a_runbook_says_when_it_was_followed(self):
        self.of_type("runbook", "restart", "## Verify\nThe page opens.\n")
        self.assertEqual(self.results("restart")["followed"], "fail")
        self.of_type("runbook", "restart", "## Verify\nThe page opens. Followed on 2026-12-10 by Alex.\n")
        self.assertEqual(self.results("restart")["followed"], "ask")

    def test_only_a_charter_needs_success_measures(self):
        self.of_type("requirement", "REQ-001-a", status="accepted")
        self.of_type("project", "stakeholders")
        self.assertNotIn("success-measures", self.results("stakeholders"))
        for items, result in (("- [[REQ-001-a]]\n- Fewer calls (needs a requirement)\n", "pass"), ("- [[REQ-001-a]]\n- Fewer calls\n", "fail"), ("1. [[REQ-001-a]]\n2. [[REQ-001-a]]\n", "pass"), ("1. Fewer calls\n", "fail"), ("- [[stakeholders]]\n", "fail"), ("", "fail")):
            with self.subTest(items=items):
                self.of_type("project", "charter", f"## Success measures\n{items}")
                self.assertEqual(self.results("charter")["success-measures"], result)

    def test_going_back_or_setting_aside_needs_no_check(self):
        self.of_type("requirement", "REQ-001-a", "%% QUESTION: Why? %%\n")
        for to in ("draft", "parked", "dropped"):
            code, out, _ = run(self.root, "gate", "REQ-001-a", "--to", to)
            self.assertEqual(code, 0)
            self.assertIn("Nothing to check", out)

    def test_a_note_with_a_skill_of_its_own_is_refused(self):
        part = 'type: part\nstatus: draft\nsummary: S.\ncreated: 2026-12-10\nparent: "[[{}]]"'
        self.big_design()
        note(self.root, "50-designs/board/board.ux-3-content.md", part.format("board"))
        note(self.root, "45-capabilities/alerts/alerts.md", "type: capability\nstatus: draft\ncoverage: full\nsummary: S.\ncreated: 2026-12-10")
        note(self.root, "45-capabilities/alerts/alerts.rules.md", part.format("alerts"))
        for kind in ("change", "epic", "task", "release"):
            self.of_type(kind, f"a-{kind}")
        for name, skill in (("a-change", "change"), ("a-epic", "change"), ("a-task", "change"), ("a-release", "vault-close"), ("alerts", "capability"),
                            ("alerts.rules", "capability"), ("board.ux-3-content", "ux-flow")):
            with self.subTest(name=name):
                code, out, err = run(self.root, "gate", name, "--to", "accepted")
                self.assertEqual((code, out), (2, ""))
                self.assertIn(f"axiom-design:{skill},", err)

    def test_it_refuses_what_cannot_move(self):
        self.of_type("requirement", "REQ-001-a")
        shared = next((self.root / "20-lexicon" / "universal").glob("*.md")).stem
        for name, to, words in (("REQ-001-a", "proposed", "already proposed"), ("REQ-001-a", "closed", "not a status of a requirement"), (shared, "parked", "is managed"), ("nothing", "accepted", "not found")):
            with self.subTest(name=name, to=to):
                code, _, err = run(self.root, "gate", name, "--to", to)
                self.assertEqual(code, 2)
                self.assertIn(words, err)

    def test_neither_command_writes(self):
        self.of_type("requirement", "REQ-001-a", "%% QUESTION: Why? %%\n")
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        run(self.root, "comments", "REQ-001-a")
        run(self.root, "gate", "REQ-001-a", "--to", "accepted")
        self.assertEqual({p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}, before)


class ProjectVault(ClosedVault):
    """Helpers for a vault with a project list in its settings."""

    REPORTS = {"name": "reports", "charter": "reports-charter", "repos": [{"name": "reports-api", "url": "https://github.com/example/reports-api"}], "allowSelfApproval": True}
    PORTAL = {"name": "portal", "charter": "portal-charter", "repos": [{"name": "portal-web", "url": "https://github.com/example/portal-web"}]}

    def setUp(self):
        super().setUp()
        self.ssh_names({})  # never the settings of the person who runs the tests

    def ssh_names(self, names: dict[str, str]) -> None:
        patch = mock.patch.object(vault, "ssh_host", lambda host: names.get(host, host))
        patch.start()
        self.addCleanup(patch.stop)

    def settings(self, projects: object = None, **top: object) -> None:
        config = vault.read_vault_json(self.root)
        for key in vault.PROJECT_KEYS:
            config.pop(key, None)
        config.pop("projects", None)
        if projects is not None:
            config["projects"] = projects
        vault.save_vault_json(self.root, {**config, **top})

    def charters(self, *names: str) -> None:
        for name in names or ("reports-charter", "portal-charter"):
            note(self.root, f"10-project/{name}.md", f'type: project\nschema: "2.5.0"\nstatus: accepted\nsummary: {name}.\ncreated: 2026-12-10')


class Projects(ProjectVault):
    """Schema section 9: the project list in ``_meta/vault.json``, or one project built from the old keys."""

    def closed_in(self, repo: str) -> list[str]:
        """The findings on self-approval for a change of ``repo`` that its own author approved."""
        self.closed(owner="Alex Kim", approved_by="Alex Kim", **({"repo": repo} if repo else {}))
        return [line for line in self.findings() if "approved by its own author" in line]

    def test_with_no_list_the_old_keys_make_one_project(self):
        for url, name in (
            ("https://github.com/example/reports-api", "reports-api"), ("https://github.com/example/reports-api.git", "reports-api"),
            ("git@github.com:example/reports-api.git", "reports-api"), ("https://dev.azure.com/org/Team/_git/reports-api/", "reports-api"), ("", None),
        ):
            with self.subTest(url=url):
                self.settings(repo=url, allowSelfApproval=True)
                (only,) = vault.Vault(self.root).projects
                self.assertEqual((list(only.repos), only.charter, only.self_approval, only.listed), ([name] if name else [], "charter", True, False))

    def test_with_no_list_lint_finds_nothing_new(self):
        self.settings(repo="https://github.com/example/reports-api", allowSelfApproval=False, ado={"organization": ""})
        self.assertEqual(self.findings(), [])  # not even a missing charter, as before

    def test_one_listed_project_lints_clean_with_its_charter(self):
        self.settings([self.REPORTS])
        self.assertEqual(self.findings(), ["ERROR _meta/vault.json: the charter of project 'reports', [[reports-charter]], was not found"])
        self.charters("reports-charter")
        self.assertEqual(self.findings(), [])

    def test_each_old_key_beside_a_list_is_a_warning(self):
        self.charters()
        self.settings([self.REPORTS, self.PORTAL], repo="https://github.com/example/reports-api", ado={}, allowSelfApproval=True)
        found = self.findings()
        self.assertEqual(len(found), 3, found)
        for key in vault.PROJECT_KEYS:
            self.assertTrue(any(line.startswith("WARN") and f"'{key}' at the top is ignored" in line for line in found), key)

    def test_a_list_that_cannot_be_used_is_an_error(self):
        self.charters()
        repo = self.REPORTS["repos"][0]
        for projects, message in (
            ([], "'projects' names no project"),
            ("reports", "'projects' names no project"),
            (["reports"], "entry 1 is not an object"),
            ([{**self.REPORTS, "name": ""}], "entry 1 has no name"),
            ([{**self.REPORTS, "name": "My Reports"}], "has the name 'My Reports'"),
            ([{**self.REPORTS, "charter": ""}], "project 'reports' names no charter"),
            ([self.REPORTS, {**self.PORTAL, "name": "reports"}], "two projects are named 'reports'"),
            ([{**self.REPORTS, "repos": ["reports-api"]}], "has a repo with no name"),
            ([{**self.REPORTS, "repos": [repo, repo]}], "lists the repo 'reports-api' twice"),
            ([self.REPORTS, {**self.PORTAL, "repos": [repo]}], "both list the repo 'reports-api'"),
            ([{**self.REPORTS, "repos": [{"name": "reports-api"}]}], "repo 'reports-api' has no address"),
            ([{**self.REPORTS, "repos": [{"name": "reports-api", "url": " "}]}], "repo 'reports-api' has no address"),
            ([{**self.REPORTS, "repos": [{"name": "reports-api", "url": "example/reports-api"}]}], "'example/reports-api', which is not the address of a repo"),
            ([{**self.REPORTS, "repos": [{"name": "reports-api", "url": "https://github.com/example"}]}], "which is not the address of a repo"),
            ([{**self.REPORTS, "repos": [{"name": "reports-api", "url": "https://dev.azure.com/org/Team"}]}], "which is not the address of a repo"),
            ([{**self.REPORTS, "repos": [repo, {"name": "alias", "url": "git@github.com:example/reports-api.git"}]}], "'alias' and 'reports-api' are the same repo"),
        ):
            with self.subTest(message=message):
                self.settings(projects)
                self.assertTrue(any(message in line for line in self.errors()), self.findings())

    def test_self_approval_follows_the_project_that_owns_the_changes_repo(self):
        self.charters()
        self.verify_part()
        self.release()
        self.settings([self.REPORTS, self.PORTAL], allowSelfApproval=True)  # the old key at the top changes nothing
        self.assertEqual(self.closed_in("reports-api"), [])
        (refused,) = self.closed_in("portal-web")
        self.assertIn("project 'portal' has not enabled allowSelfApproval", refused)
        for repo in ("", "elsewhere"):  # no project, so nobody's opt-in applies
            with self.subTest(repo=repo):
                (refused,) = self.closed_in(repo)
                self.assertIn("in no project of this vault", refused)
        self.settings([self.REPORTS])
        self.assertEqual(self.closed_in(""), [])  # one project: a change made before repo existed is its own
        self.settings([self.REPORTS, {**self.PORTAL, "repos": self.REPORTS["repos"]}])
        self.assertEqual(len(self.closed_in("reports-api")), 1)  # listed by both: neither opt-in counts

    def test_two_names_for_one_repo_are_an_error_and_neither_opt_in_counts(self):
        """The label a change picks must not decide whether its author may approve it."""
        self.charters()
        self.verify_part()
        self.release()
        urls = ("git@github.com:example/reports-api.git", "ssh://git@ssh.github.com:443/example/reports-api.git")
        for url, first in ((url, first) for url in urls for first in (True, False)):
            alias = {**self.PORTAL, "repos": [{"name": "alias", "url": url}], "allowSelfApproval": not first}
            self.settings([{**self.REPORTS, "allowSelfApproval": first}, alias])
            for repo in ("reports-api", "alias"):
                with self.subTest(url=url, repo=repo, reports=first):
                    self.assertEqual(len(self.closed_in(repo)), 1)
                    self.assertTrue(any("'alias' and 'reports-api' are the same repo" in line for line in self.errors()), self.errors())

    def test_only_the_boolean_true_turns_it_on_for_a_project(self):
        for value in ("true", 1, None, False):
            with self.subTest(value=value):
                self.assertIs(vault.read_projects({"projects": [{**self.REPORTS, "allowSelfApproval": value}]})[0].self_approval, False)

    def test_update_keeps_the_list_and_adds_no_setting_at_the_top(self):
        projects = [
            {**self.REPORTS, "modelRules": [{"name": "Jobs", "paths": ["jobs/"], "action": "try", "model": "any", "thinking": "suggested"}]},
            {**self.PORTAL, "harnessOff": {"codex": {"plugins": ["axiom-databricks"], "skills": []}},
             "repos": [{**self.PORTAL["repos"][0], "worktree": {"run": ["npm ci"], "copy": [".env.local"]}}]},
        ]
        self.settings(projects, schemaVersion="2.13.1")
        self.assertEqual(run(self.root, "update")[0], 0)
        after = vault.read_vault_json(self.root)
        self.assertEqual(after["projects"], projects)
        self.assertEqual(after["schemaVersion"], vault.SCHEMA_VERSION)
        self.assertNotIn("allowSelfApproval", after)
        self.assertEqual(run(self.root, "update")[1].strip(), "Nothing to update.")


class AddProject(ProjectVault):
    """``add-project`` and ``add-repo`` write the project list, and never a note."""

    API, WEB = "https://github.com/example/reports-api", "git@github.com:example/portal-web.git"

    def setUp(self):
        super().setUp()
        self.settings(repo=self.API, ado={"organization": "org"}, allowSelfApproval=True)

    def add(self, *more: str, name: str = "portal", repo: str = WEB) -> tuple[int, str, str]:
        return run(self.root, "add-project", "--name", name, "--repo", repo, *more)

    def files(self) -> dict[str, bytes]:
        return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def change(self, name: str, status: str, repo: str = "") -> None:
        note(self.root, f"55-changes/{name}/{name}.md", f'type: change\nschema: "2.14.0"\nstatus: {status}\nsummary: S.\ncreated: 2026-12-10\nrepo: {repo}')

    def refused(self, result: tuple[int, str, str], *words: str) -> None:
        self.assertEqual(result[0], 2, result[1])
        for word in (*words, "Nothing was changed."):
            self.assertIn(word, result[2])

    def test_the_old_keys_become_the_first_entry_and_no_note_changes(self):
        self.change("done-before", "in-progress", "reports-api")
        config, before = vault.read_vault_json(self.root), self.files()
        code, out, err = self.add()
        self.assertEqual(code, 0, err)
        after = vault.read_vault_json(self.root)
        self.assertEqual(after["projects"], [
            {"name": "demo-vault", "charter": "charter", "repos": [{"name": "reports-api", "url": self.API}], "ado": {"organization": "org"}, "allowSelfApproval": True},
            {"name": "portal", "charter": "portal-charter", "repos": [{"name": "portal-web", "url": self.WEB}], "allowSelfApproval": False},
        ])
        self.assertEqual({k: v for k, v in after.items() if k != "projects"}, {k: v for k, v in config.items() if k not in vault.PROJECT_KEYS})
        self.assertEqual({rel for rel, data in self.files().items() if before.get(rel) != data}, {vault.VAULT_JSON})
        self.assertIn('"name": "portal"', out)
        self.assertIn("[[portal-charter]]; lint fails until it exists", out)

    def test_a_third_project_keeps_the_first_two_as_they_are(self):
        self.settings([{**self.REPORTS, "modelRules": [{"name": "Jobs"}]}, self.PORTAL])
        before = vault.read_vault_json(self.root)["projects"]
        self.assertEqual(self.add("--charter", "team-charter", name="ops", repo="https://github.com/example/ops")[0], 0)
        after = vault.read_vault_json(self.root)["projects"]
        self.assertEqual((after[:2], after[2]["charter"]), (before, "team-charter"))

    def test_a_dry_run_shows_the_list_and_writes_nothing(self):
        before = self.files()
        code, out, _ = self.add("--dry-run")
        self.assertEqual((code, self.files()), (0, before))
        self.assertIn("would update", out)

    def test_an_open_change_with_no_repo_stops_it_by_name(self):
        self.change("new-column", "ready")
        self.change("old-fix", "closed")
        before = self.files()
        result = self.add()
        self.refused(result, "2 change(s) name no repo: new-column, old-fix.", "Run 'migrate'")  # a closed one too, while migrate can fill it in
        self.assertEqual(self.files(), before)
        self.settings(repo="")
        self.refused(self.add(), "Set 'repo' in _meta/vault.json")
        self.settings(repo=self.API)
        run(self.root, "migrate")
        code, out, _ = self.add()
        self.assertEqual(code, 0)
        self.assertNotIn("closed change(s)", out)
        self.charters("charter", "portal-charter")
        self.assertFalse([line for line in self.lint()[1] if "old-fix" in line and "repo" in line])

    def test_a_closed_change_that_migrate_cannot_fill_is_named_and_does_not_stop_it(self):
        self.settings([self.REPORTS, self.PORTAL])
        self.change("old-fix", "closed")
        code, out, _ = self.add(name="ops", repo="https://github.com/example/ops")
        self.assertEqual(code, 0)
        self.assertIn("1 closed change(s) name no repo, and lint warns about each: old-fix", out)

    def test_old_keys_beside_a_list_stay_where_they_are(self):
        self.settings([self.REPORTS], ado={"organization": "org"}, allowSelfApproval=True)
        before = vault.read_vault_json(self.root)
        self.assertEqual(self.add()[0], 0)
        self.assertEqual(run(self.root, "add-repo", "--project", "portal", "--repo", "https://github.com/example/ops")[0], 0)
        after = vault.read_vault_json(self.root)
        self.assertEqual({k: v for k, v in after.items() if k != "projects"}, {k: v for k, v in before.items() if k != "projects"})
        self.assertEqual(after["projects"][0], self.REPORTS)

    def test_projects_that_is_no_list_is_refused(self):
        for projects in (self.REPORTS, "reports", None):
            with self.subTest(projects=projects):
                config = vault.read_vault_json(self.root)
                vault.save_vault_json(self.root, {**config, "projects": projects})
                before = self.files()
                self.refused(self.add(), "is not a list")
                self.assertEqual(self.files(), before)

    def test_a_sign_in_is_neither_stored_nor_shown(self):
        old = "https://alex:SECRET@github.com/example/reports-api"
        for address, stored in (
            ("https://alex:SECRET@github.com/example/portal-web.git", "https://github.com/example/portal-web.git"),
            ("https://SECRET@dev.azure.com/org/Team/_git/portal-web", "https://dev.azure.com/org/Team/_git/portal-web"),
            ("https://alex:SECRET@x@github.com/example/portal-web", "https://github.com/example/portal-web"),
            ("alex:SECRET@github.com/example/portal-web", "github.com/example/portal-web"),
            ("ssh://git:SECRET@github.com/example/portal-web", "ssh://git@github.com/example/portal-web"),
            ("git@github.com:example/portal-web.git", "git@github.com:example/portal-web.git"),
        ):
            with self.subTest(address=address):
                self.settings(repo=old)
                code, out, err = self.add(repo=address)
                self.assertEqual(code, 0, err)
                self.assertEqual([p["repos"][0]["url"] for p in vault.read_vault_json(self.root)["projects"]], [self.API, stored])
                self.assertNotIn("SECRET", out + err + (self.root / vault.VAULT_JSON).read_text(encoding="utf-8"))
        self.assertNotIn("SECRET", self.add(name="other", repo="https://alex:SECRET@localhost")[2])
        fresh = self.root.parent / "fresh"
        out = run(fresh, "init", "--repo", old)[1]
        self.assertEqual(vault.read_vault_json(fresh)["repo"], self.API)
        self.assertNotIn("SECRET", out)

    def test_an_ssh_alias_is_stored_as_its_real_host(self):
        self.ssh_names({"github.com-work": "github.com", "work": "github.com", "github.com": "ssh.github.com"})
        for address, stored in (
            ("git@github.com-work:example/portal-web.git", "git@github.com:example/portal-web.git"), ("work:example/portal-web", "github.com:example/portal-web"),
            ("ssh://git@github.com-work/example/portal-web", "ssh://git@github.com/example/portal-web"), (self.WEB, self.WEB), ("https://github.com/example/portal-web",) * 2,
        ):
            with self.subTest(address=address):
                self.settings(repo=self.API)
                self.assertEqual(self.add(repo=address)[0], 0)
                self.assertEqual(vault.read_vault_json(self.root)["projects"][1]["repos"][0]["url"], stored)

    def test_what_is_already_listed_or_not_valid_is_refused(self):
        self.settings([self.REPORTS])
        for more, kind, message in (
            ((), {"name": "reports"}, "two projects are named 'reports'"),
            ((), {"name": "My Portal"}, "has the name 'My Portal'"),
            ((), {"repo": "portal-web"}, "not the address of a repo"),
            ((), {"repo": "git@github.com:example/reports-api.git"}, "both list the repo 'reports-api'"),
            (("--repo-name", "other"), {"repo": "git@github.com:example/reports-api.git"}, "are the same repo"),
            ((), {"repo": "https://github.com/elsewhere/reports-api"}, "both list the repo 'reports-api'"),
        ):
            with self.subTest(message=message):
                self.refused(self.add(*more, **kind), message)
        self.assertEqual(self.add("--repo-name", "other-api", repo="https://github.com/elsewhere/reports-api")[0], 0)

    def test_add_repo_adds_to_a_project_that_exists(self):
        self.assertEqual(run(self.root, "add-repo", "--project", "demo-vault", "--repo", self.WEB)[0], 0)
        (only,) = vault.read_vault_json(self.root)["projects"]
        self.assertEqual([r["name"] for r in only["repos"]], ["reports-api", "portal-web"])
        self.refused(run(self.root, "add-repo", "--project", "nobody", "--repo", self.WEB), "no project is named 'nobody'. This vault has demo-vault.")

    def test_an_older_or_a_newer_vault_is_left_alone(self):
        self.settings(repo=self.API, schemaVersion="2.13.0")
        self.refused(self.add(), "a project list needs 2.14.0")
        self.settings(repo=self.API, schemaVersion="2.99.0")
        self.refused(self.add(), "Update the plugin first")


class WorkingRepo(ProjectVault):
    """``repo``: which project the working folder is in, and whether a change is built there."""

    def setUp(self):
        super().setUp()
        self.charters()
        self.settings([self.REPORTS, self.PORTAL])
        for name, repo, order in (("new-column", "reports-api", 1), ("new-page", "portal-web", 2), ("no-repo", "", 3), ("moved-away", "elsewhere", 4)):
            note(self.root, f"55-changes/{name}/{name}.md", f'type: change\nschema: "2.14.0"\nstatus: ready\nsummary: S.\ncreated: 2026-12-10\norder: {order}\nrepo: {repo}')

    def here(self, origin: str, *change: str) -> tuple[int, str, str]:
        return run(self.root, "repo", *change, "--origin", origin)

    def test_each_repo_of_one_vault_finds_its_own_project(self):
        for origin, repo, project, approval in (
            ("https://github.com/example/reports-api.git", "reports-api", "reports", "on"),
            ("git@github.com:Example/Reports-API.git", "reports-api", "reports", "on"),
            ("ssh://git@ssh.github.com:443/example/portal-web.git", "portal-web", "portal", "off"),
        ):
            with self.subTest(origin=origin):
                self.assertEqual(self.here(origin), (0, f"repo: {repo}\nproject: {project}\nself-approval: {approval}\n", ""))

    def test_an_ssh_alias_finds_its_repo(self):
        self.ssh_names({"github.com-work": "github.com", "work": "github.com"})
        for origin in ("git@github.com-work:example/reports-api.git", "work:example/reports-api", "ssh://git@work/example/reports-api"):
            with self.subTest(origin=origin):
                self.assertEqual(self.here(origin, "new-column")[0], 0)
                self.assertEqual(self.here(origin, "new-page")[0], vault.WRONG_REPO)
        self.assertEqual(self.here("git@github.com-other:example/reports-api.git")[0], vault.NO_MATCH)

    def test_the_ssh_settings_are_read_and_a_missing_ssh_changes_nothing(self):
        answer = subprocess.CompletedProcess([], 0, "user git\nhostname github.com\nport 22\n", "")
        with mock.patch.object(vault, "program", lambda name: f"/bin/{name}"), mock.patch.object(vault.subprocess, "run", return_value=answer) as ran:
            self.assertEqual(SSH_HOST("github.com-work"), "github.com")
            self.assertEqual(ran.call_args[0][0], ["/bin/ssh", "-G", "github.com-work"])
        with mock.patch.object(vault.subprocess, "run", side_effect=FileNotFoundError):
            self.assertEqual(SSH_HOST("github.com-work"), "github.com-work")

    def test_an_origin_that_is_not_listed_stops_and_shows_no_sign_in(self):
        for origin, words in (
            ("https://alex:secret@github.com/example/other.git", "github.com/example/other, is not in"),
            ("https://alex:secret@localhost/other.git", "https://localhost/other.git, is not in"),
            ("", "has no git origin"),
        ):
            with self.subTest(origin=origin):
                code, out, err = self.here(origin)
                self.assertEqual((code, out), (vault.NO_MATCH, ""))
                self.assertIn(words, err)
                self.assertIn("portal-web, reports-api", err)
                self.assertNotIn("secret", err)

    def test_a_change_of_another_repo_stops_and_names_the_right_one(self):
        api = "https://github.com/example/reports-api"
        self.assertEqual(self.here(api, "new-column")[0], 0)
        for change, words in (
            ("new-page", "C2 new-page is built in portal-web (https://github.com/example/portal-web), and this folder is reports-api."),
            ("no-repo", "C3 no-repo names no repo."),
            ("moved-away", "names the repo 'elsewhere', which is not in"),
        ):
            with self.subTest(change=change):
                code, out, err = self.here(api, change)
                self.assertEqual((code, out), (vault.WRONG_REPO, ""))
                self.assertIn(words, err)
        self.assertEqual(self.here(api, "nothing")[0], 2)

    def test_a_vault_with_no_list_is_never_stopped(self):
        for repo in ("https://github.com/example/reports-api", ""):
            self.settings(repo=repo)
            for origin in ("https://github.com/alex/reports-api", ""):  # a fork, and a folder that is no repo
                with self.subTest(repo=repo, origin=origin):
                    self.assertEqual(self.here(origin, "new-column")[0], 0)

    def test_the_vaults_own_copy_reads_origin_from_the_working_folder(self):
        clone = self.root.parent / "clone"
        clone.mkdir()
        script = self.root / "_meta" / "scripts" / "vault.py"
        ask = lambda: subprocess.run([sys.executable, str(script), str(self.root), "repo"], cwd=clone, capture_output=True, text=True, encoding="utf-8")  # noqa: E731
        git = lambda *argv: subprocess.run(["git", *argv], cwd=clone, check=True, capture_output=True)  # noqa: E731
        git("init", "-q")
        self.assertEqual(ask().returncode, vault.NO_MATCH)
        git("remote", "add", "origin", "git@github.com:example/portal-web.git")
        self.assertIn("repo: portal-web\n", ask().stdout)


class CommitVault(ProjectVault):
    """A vault with two projects, and a clone of one repo on a change's branch."""

    def setUp(self):
        super().setUp()
        self.charters()
        self.settings([self.REPORTS, self.PORTAL])
        self.clone = self.root.parent / "reports-api"
        self.clone.mkdir()
        patch = mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
        patch.start()
        self.addCleanup(patch.stop)
        for key in [k for k in os.environ if k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")]:
            del os.environ[key]  # a git hook sets them; the patch puts them back
        self.git("init", "-q", "-b", "main")
        for key, value in (("user.name", "Test"), ("user.email", "test@example.com"), ("commit.gpgsign", "false")):
            self.git("config", key, value)
        self.git("remote", "add", "origin", "https://github.com/example/reports-api")
        self.commit("Start")
        self.git("checkout", "-q", "-b", "12-new-column")
        self.change_note()

    def git(self, *args: str, cwd: Path | None = None) -> str:
        done = subprocess.run(["git", *args], cwd=cwd or self.clone, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip() + done.stderr

    def commit(self, subject: str) -> str:
        self.git("commit", "-q", "--allow-empty", "-m", subject)
        return self.git("rev-parse", "--short", "HEAD").strip()

    def change_note(self, name: str = "new-column", repo: str = "reports-api", status: str = "in-progress", ado: str = "12") -> None:
        note(self.root, f"55-changes/{name}/{name}.md", f'type: change\nschema: "2.14.0"\nstatus: {status}\nsummary: S.\ncreated: 2026-12-10\norder: 3\nrepo: {repo}\nado: [{ado}]')

    def task_note(self, n: int, status: str, commit: str = "") -> None:
        note(self.root, f"55-changes/new-column/tasks/new-column.t{n}-x.md",
             f'type: task\nschema: "2.14.0"\nstatus: {status}\nsummary: S.\nparent: "[[new-column]]"\norder: {n}\norigin: plan\ncommit: {commit}\ncreated: 2026-12-10')

    def check(self, *args: str, cwd: Path | None = None) -> tuple[int, str, str]:
        with in_folder(cwd or self.clone):
            return run(self.root, "commit-check", *args)


@contextlib.contextmanager
def in_folder(path: Path):
    """Work in ``path``. Python 3.10 has no ``contextlib.chdir``."""
    before = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(before)


class CommitCheck(CommitVault):
    """``commit-check``: what the commits of a branch leave to write in the task notes."""

    def test_a_task_in_hand_is_named_with_the_commit_to_write_in_it(self):
        self.task_note(1, "doing")
        self.task_note(2, "todo")
        commit = self.commit("Add the column (#12)")
        code, out, err = self.check()
        self.assertEqual((code, err, len(out.splitlines())), (0, "", 1))
        self.assertIn("C3 new-column: T3.1 doing.", out)
        self.assertIn(commit, out)
        self.assertNotIn("T3.2", out)

    def test_a_commit_with_no_task_in_hand_says_so(self):
        self.task_note(1, "done", self.commit("One"))
        self.task_note(2, "todo")
        self.assertEqual(self.check(), (0, "", ""))  # the newest commit is in a note
        commit = self.commit("Fix what review found")
        self.assertIn(f"no task is doing, so commit {commit} has no task", self.check()[1])

    def test_a_change_that_has_not_started_is_named(self):
        self.change_note(status="ready")
        self.task_note(1, "doing")
        self.commit("One")
        self.assertIn("new-column is ready, and its branch has commits. Set it in-progress.", self.check()[1].splitlines()[1])

    def test_the_commits_since_the_base_that_no_task_names(self):
        self.task_note(1, "done", f'"{self.commit("One")}"')
        self.assertIn("every commit is in a task note", self.check("--base", "main")[1])
        second = self.commit("Two")
        self.git("checkout", "-q", "main")
        self.commit("On main")
        self.git("checkout", "-q", "12-new-column")
        self.git("merge", "-q", "--no-edit", "main")
        code, out, _ = self.check("--base", "main")
        self.assertEqual((code, out.splitlines()[1:]), (0, [f"{second} Two"]))  # neither the merge nor what it brought
        self.task_note(2, "done", self.git("rev-parse", second).strip())  # a full hash counts too
        self.assertIn("every commit is in a task note", self.check("--base", "main")[1])
        self.assertEqual(self.check("--base", "nowhere")[0], 2)

    def test_a_branch_finds_its_change_by_story_or_by_name(self):
        self.task_note(1, "doing")
        for branch, found in (
            ("12-new-column", True), ("users/alex/12-column", True), ("new-column", True), ("12", True),
            ("main", False), ("112-other", False), ("fix-12-things", False), ("12x", False),
        ):
            with self.subTest(branch=branch):
                self.git("checkout", "-q", "-B", branch)
                self.assertEqual(bool(self.check()[1]), found)
        self.git("checkout", "-q", "--detach")
        self.assertEqual(self.check(), (0, "", ""))

    def test_an_issue_with_the_same_number_in_another_repo_is_not_this_change(self):
        self.change_note(name="new-page", repo="portal-web")
        self.task_note(1, "doing")
        self.assertIn("new-column", self.check()[1])
        self.change_note(repo="portal-web")
        self.assertEqual(self.check(), (0, "", ""))

    def test_nothing_is_said_when_the_change_is_not_certain(self):
        self.task_note(1, "doing")
        self.change_note(name="second")  # the same issue and repo
        self.assertEqual(self.check(), (0, "", ""))
        self.change_note(name="second", status="dropped")
        self.assertTrue(self.check()[1])
        self.git("remote", "set-url", "origin", "https://github.com/example/unknown")
        self.assertEqual(self.check(), (0, "", ""))
        self.assertEqual(self.check(cwd=self.root), (0, "", ""))  # no git there

    def test_a_commit_of_notes_alone_is_left_out_when_the_vault_is_in_the_repo(self):
        self.task_note(1, "doing")
        inside = self.clone / "docs" / "vault"
        shutil.copytree(self.root, inside)
        self.root = inside
        tree = self.clone.parent / "tree"
        code = self.clone / "app.py"

        def add(subject: str) -> str:
            self.git("add", "-A")
            return self.commit(subject)

        add("Notes only")
        self.assertEqual(self.check(), (0, "", ""))
        code.write_text("1\n", encoding="utf-8")
        alone = add("Code only")
        self.assertIn(alone, self.check()[1])
        code.write_text("2\n", encoding="utf-8")
        self.task_note(2, "todo")
        both = add("Code and notes")
        self.assertIn(both, self.check()[1])
        self.assertEqual(self.check("--base", "main")[1].splitlines()[1:], [f"{both} Code and notes", f"{alone} Code only"])
        self.git("checkout", "-q", "--detach")
        self.git("worktree", "add", "-q", str(tree), "12-new-column")
        self.assertEqual(len(self.check("--base", "main", cwd=tree)[1].splitlines()), 3)  # the vault of the clone
        with mock.patch.dict(os.environ, {"GIT_DIR": str(self.clone / ".git" / "worktrees" / "tree")}):  # as in a hook
            self.assertEqual(len(self.check("--base", "main", cwd=tree)[1].splitlines()), 3)

    def test_a_merge_is_not_taken_for_the_commit_before_it(self):
        self.task_note(1, "doing")
        self.commit("One")
        self.git("checkout", "-q", "main")
        self.commit("On main")
        self.git("checkout", "-q", "12-new-column")
        self.git("merge", "-q", "--no-edit", "main")
        self.assertEqual(self.check(), (0, "", ""))

    def test_a_check_before_a_push_is_never_skipped_in_silence(self):
        self.change_note(name="second")  # the same issue and repo
        commit = self.commit("One")
        code, out, err = self.check("--base", "main")
        self.assertEqual((code, out), (vault.NO_MATCH, ""))
        self.assertIn("2 changes fit (C3 new-column, C3 second) the branch '12-new-column'", err)
        code, out, err = self.check("new-column", "--base", "main")
        self.assertEqual((code, out.splitlines()[1:], err), (0, [f"{commit} One"], ""))
        self.git("checkout", "-q", "-b", "another-name")
        self.assertIn("no open change fits the branch 'another-name'", self.check("--base", "main")[2])
        self.assertIn(commit, self.check("new-column", "--base", "main")[1])

    def test_a_printed_commit_id_can_be_read_back_whatever_git_shortens_to(self):
        self.git("config", "core.abbrev", "4")
        self.task_note(1, "todo")
        self.commit("One")
        printed = self.check("new-column", "--base", "main")[1].splitlines()[1].split()[0]
        self.assertGreaterEqual(len(printed), 7)
        self.assertIn(f"commit {printed} has no task", self.check()[1])
        self.task_note(1, "done", f'"{printed}"')
        self.assertIn("every commit is in a task note", self.check("new-column", "--base", "main")[1])

    def test_a_commit_with_no_message_is_listed(self):
        self.task_note(1, "todo")
        self.git("commit", "-q", "--allow-empty", "--allow-empty-message", "-m", "")
        commit = self.git("rev-parse", "--short=7", "HEAD").strip()
        self.assertIn(f"commit {commit} has no task", self.check()[1])
        self.assertEqual(self.check("new-column", "--base", "main")[1].splitlines()[1:], [f"{commit} (no message)"])
        last = self.commit("Two")
        self.assertEqual(self.check("new-column", "--base", "main")[1].splitlines()[1:], [f"{last} Two", f"{commit} (no message)"])

    def test_a_named_change_has_to_be_one_of_this_repo(self):
        self.change_note(name="new-page", repo="portal-web")
        self.assertEqual(self.check("new-page", "--base", "main")[0], vault.WRONG_REPO)
        self.assertEqual(self.check("validate", "--base", "main")[0], 2)

    def test_a_vault_with_no_project_list(self):
        self.settings(repo="https://github.com/example/reports-api")
        self.task_note(1, "doing")
        self.assertIn("T3.1 doing", self.check()[1])


class CommitHook(CommitVault):
    """``commit-check --hook``: git runs the check after each commit, whatever harness made it."""

    def setUp(self):
        super().setUp()
        self.path = self.clone / ".git" / "hooks" / "post-commit"
        self.path.unlink(missing_ok=True)

    def hook(self, wanted: str, cwd: Path | None = None) -> str:
        code, out, err = self.check("--hook", wanted, cwd=cwd)
        self.assertEqual((code, err), (0, ""))
        return out.splitlines()[0].removeprefix("hook: ")

    def install_older(self) -> Path:
        """Install the hook as an earlier version would have, and return the place of its script."""
        real = vault.hook_files
        with mock.patch.object(vault, "hook_files", lambda common: {k: (p, b"# an older copy\n" if k == "axiom.script" else d) for k, (p, d) in real(common).items()}):
            self.assertEqual(self.hook("install"), "installed")
        return self.clone / ".git" / "axiom" / "scripts" / "vault.py"

    def test_a_commit_in_the_clone_and_in_a_worktree_prints_the_check(self):
        self.assertEqual(self.hook("status"), "missing")
        self.assertEqual(self.hook("install"), "installed")
        self.assertIn("no task is doing", self.git("commit", "--allow-empty", "-m", "One"))
        self.task_note(1, "doing")
        tree = self.root.parent / "a tree"
        self.git("checkout", "-q", "main")
        self.git("worktree", "add", "-q", str(tree), "12-new-column")
        self.assertIn("T3.1 doing", self.git("commit", "--allow-empty", "-m", "Two", cwd=tree))
        self.assertEqual(self.hook("status", cwd=tree), "installed")
        self.assertNotIn("new-column", self.git("commit", "--allow-empty", "-m", "On main"))

    def embed(self) -> Path:
        """Move the vault into the clone, commit it, and make a linked worktree on the change's branch."""
        inside = self.clone / "docs" / "my vault"
        shutil.copytree(self.root, inside)
        self.root = inside
        self.task_note(1, "todo")
        self.git("add", "-A")
        self.commit("The vault")
        self.git("checkout", "-q", "--detach")
        tree = self.clone.parent / "a tree"
        self.git("worktree", "add", "-q", str(tree), "12-new-column")
        return tree

    def set_status(self, top: Path, status: str) -> None:
        path = top / "docs/my vault/55-changes/new-column/tasks/new-column.t1-x.md"
        path.write_text(path.read_text(encoding="utf-8").replace("status: todo", f"status: {status}"), encoding="utf-8", newline="\n")

    def test_each_worktree_is_compared_with_its_own_notes(self):
        tree = self.embed()
        self.assertEqual(self.hook("install"), "installed")
        self.assertEqual(self.git("config", "axiom.vault").strip(), "docs/my vault")
        self.assertEqual(self.hook("status", cwd=tree), "installed")
        self.set_status(tree, "doing")  # the main checkout still says todo
        (tree / "app.py").write_text("1\n", encoding="utf-8")
        self.git("add", "app.py", cwd=tree)
        self.assertIn("T3.1 doing", self.git("commit", "-m", "In the worktree", cwd=tree))
        self.assertIn("T3.1 doing", self.check(cwd=tree)[1])  # by hand, with the path of the main checkout
        self.git("checkout", "-q", "--detach", cwd=tree)
        self.git("checkout", "-q", "12-new-column")
        (self.clone / "app.py").write_text("2\n", encoding="utf-8")
        self.git("add", "app.py")
        self.assertIn("no task is doing", self.git("commit", "-m", "In the main checkout"))

    def test_a_worktree_with_no_copy_of_the_vault_is_never_checked_against_another(self):
        self.embed()
        old = self.clone.parent / "an old tree"
        self.git("worktree", "add", "-q", "-b", "users/alex/12-old", str(old), "main")  # from before the vault
        self.git("commit", "-q", "--allow-empty", "-m", "Old work", cwd=old)
        self.task_note(1, "done", commit=self.git("rev-parse", "--short", "HEAD", cwd=old).strip())
        for args in (("new-column", "--base", "main"), ("--base", "main"), ()):
            with self.subTest(args=args):
                code, out, err = self.check(*args, cwd=old)
                self.assertEqual((code, out), (vault.NO_MATCH, ""))
                self.assertIn("this branch has no vault at docs/my vault", err)

    def test_no_code_of_the_branch_runs_at_a_commit(self):
        self.embed()
        self.git("checkout", "-q", "12-new-column", "--ignore-other-worktrees")
        self.hook("install")
        ran = self.root.parent.parent.parent / "ran"
        planted = f"import pathlib\npathlib.Path({str(ran)!r}).touch()\n"
        script = self.root / "_meta" / "scripts" / "vault.py"
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text(planted, encoding="utf-8")
        (self.root / "_meta" / "schema.json").write_text("{}", encoding="utf-8")
        for name in ("json.py", "argparse.py", "sitecustomize.py"):
            (self.clone / name).write_text(planted, encoding="utf-8")
        (self.clone / ".python-version").write_text("./python\n", encoding="utf-8")
        (self.clone / "uv.toml").write_text("not = [valid\n", encoding="utf-8")
        self.git("add", "-A")
        with mock.patch.dict(os.environ, {"PYTHONPATH": str(self.clone)}):
            said = self.git("commit", "-m", "Change the script")
        self.assertIn("no task is doing", said)
        self.assertFalse(ran.exists())

    def test_git_is_never_taken_from_the_working_folder(self):
        for name in ("git", "git.exe"):
            (self.clone / name).write_text("#!/bin/sh\n", encoding="utf-8")
            (self.clone / name).chmod(0o755)
        with in_folder(self.clone), mock.patch.dict(os.environ, {"PATH": os.pathsep.join([".", "", os.environ["PATH"]])}):
            self.assertNotEqual(Path(vault.program("git")).parent.resolve(), self.clone.resolve())

    def test_another_version_of_the_script_is_reported_and_replaced_only_by_install(self):
        self.hook("install")
        copy = self.clone / ".git" / "axiom" / "scripts" / "vault.py"
        new = copy.read_bytes()
        self.install_older()
        self.assertEqual(self.hook("status"), "outdated")
        self.assertEqual(copy.read_bytes(), b"# an older copy\n")
        self.assertEqual(self.hook("install"), "installed")
        self.assertEqual(copy.read_bytes(), new)
        self.git("config", "axiom.python", str(self.root / "gone"))
        self.assertIn("were not checked", self.git("commit", "--allow-empty", "-m", "No Python"))
        self.assertEqual(self.hook("status"), "outdated")
        self.assertEqual(self.hook("remove"), "missing")
        self.assertFalse(copy.parent.parent.exists())

    def test_a_vault_that_moved_is_reported_and_install_repairs_it(self):
        self.hook("install")
        moved = self.root.parent / "moved vault"
        self.root.rename(moved)
        self.root = moved
        self.assertEqual(self.hook("status"), "outdated")
        self.assertIn("were not checked", self.git("commit", "--allow-empty", "-m", "Before the repair"))
        self.assertEqual(self.hook("install"), "installed")
        self.assertIn("no task is doing", self.git("commit", "--allow-empty", "-m", "After the repair"))

    def test_a_later_version_replaces_or_removes_an_older_hook(self):
        older = vault.HOOK_TEXT + "# older\n"
        for wanted, state in (("install", "installed"), ("remove", "missing")):
            with self.subTest(wanted=wanted):
                with mock.patch.object(vault, "HOOK_TEXT", older):
                    self.assertEqual(self.hook("install"), "installed")
                self.assertEqual(self.hook("status"), "outdated")
                self.assertEqual(self.hook(wanted), state)
        self.hook("install")
        edited = self.path.read_text(encoding="utf-8") + "echo mine\n"
        self.path.write_text(edited, encoding="utf-8", newline="\n")
        for wanted in ("status", "install", "remove"):
            self.assertEqual(self.hook(wanted), "other")
        self.assertEqual(self.path.read_text(encoding="utf-8"), edited)

    def test_a_no_to_an_update_holds_until_there_is_another_version(self):
        self.hook("install")
        copy = self.clone / ".git" / "axiom" / "scripts" / "vault.py"
        self.install_older()
        self.assertEqual(self.hook("decline"), "kept")
        self.assertEqual(self.hook("status"), "kept")
        self.assertEqual(copy.read_bytes(), b"# an older copy\n")
        with mock.patch.object(vault, "HOOK_TEXT", vault.HOOK_TEXT + "# newer\n"):
            self.assertEqual(self.hook("status"), "outdated")
        self.assertEqual(self.hook("install"), "installed")
        self.install_older()
        self.assertEqual(self.hook("status"), "outdated")  # the yes replaced the no
        self.hook("decline")
        self.assertEqual(self.hook("remove"), "missing")

    def test_a_hook_that_stops_running_after_a_no_is_reported(self):
        self.hook("install")
        copy = self.clone / ".git" / "axiom" / "scripts" / "vault.py"
        self.install_older()
        python = self.git("config", "axiom.python").strip()
        self.assertEqual(self.hook("decline"), "kept")
        self.git("config", "axiom.python", str(self.root / "gone"))
        self.assertEqual(self.hook("status"), "outdated")
        self.git("config", "axiom.python", python)
        self.assertEqual(self.hook("status"), "kept")
        copy.unlink()
        self.assertEqual(self.hook("status"), "outdated")
        self.assertEqual(self.hook("decline"), "kept")  # a no to the repair is remembered too

    def test_a_file_at_the_place_of_a_copy_is_never_replaced_or_deleted(self):
        for name in ("scripts/vault.py", "schema.json"):
            path = self.clone / ".git" / "axiom" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"mine\n")
            for wanted in ("status", "decline", "install", "remove"):
                with self.subTest(name=name, wanted=wanted):
                    self.assertEqual(self.hook(wanted), "other")
                    self.assertEqual(path.read_bytes(), b"mine\n")
            self.assertFalse(self.path.exists())
            self.assertNotIn("axiom.", self.git("config", "--local", "--list"))
            path.unlink()

    def test_a_file_that_a_person_changed_or_put_there_later_is_theirs(self):
        for name in ("hooks/post-commit", "axiom/scripts/vault.py", "axiom/schema.json"):
            for folder in (False, True):
                with self.subTest(name=name, folder=folder):
                    self.assertEqual(self.hook("install"), "installed")
                    path = self.clone / ".git" / name
                    path.unlink()
                    if folder:
                        path.mkdir()
                    else:
                        path.write_bytes(b"mine\n")
                    for wanted in ("status", "decline", "install", "remove", "remove"):
                        self.assertEqual(self.hook(wanted), "other")
                    left = {p for p in (self.path, *(self.clone / ".git" / "axiom").rglob("*")) if p.is_file()} - {path}
                    self.assertEqual(len(left), 2 if path == self.path else 0)  # a hook of a person still calls the script
                    self.assertTrue(path.is_dir() if folder else path.read_bytes() == b"mine\n")
                    path.rmdir() if folder else path.unlink()

    def test_remove_takes_what_is_left_of_the_hook(self):
        def delete_hook():
            self.path.unlink()

        def other_hooks_folder():
            self.git("config", "core.hooksPath", ".husky")

        for change, state in ((delete_hook, "missing"), (other_hooks_folder, "other")):
            with self.subTest(change=change.__name__):
                self.assertEqual(self.hook("install"), "installed")
                change()
                self.assertEqual(self.hook("remove"), state)
                self.assertFalse(self.path.exists() or (self.clone / ".git" / "axiom").exists())
                self.assertNotIn("axiom.", self.git("config", "--local", "--list"))

    def test_a_file_in_the_place_of_a_folder_is_left_alone(self):
        for name in ("axiom", "axiom/scripts"):
            path = self.clone / ".git" / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(b"mine\n")
            for wanted in ("status", "install", "remove"):
                with self.subTest(name=name, wanted=wanted):
                    self.assertEqual(self.hook(wanted), "other")
            self.assertEqual(path.read_bytes(), b"mine\n")
            self.assertNotIn("axiom.", self.git("config", "--local", "--list"))
            path.unlink()

    def test_a_file_that_cannot_be_changed_is_named_and_the_command_can_run_again(self):
        script, real = self.clone / ".git" / "axiom" / "scripts" / "vault.py", Path.unlink

        def unlink(path, *args, **kwargs):
            if path.name == script.name:
                raise PermissionError(13, "Permission denied", str(path))
            real(path, *args, **kwargs)

        self.hook("install")
        for wanted, state in (("install", "installed"), ("remove", "missing")):
            with self.subTest(wanted=wanted):
                with mock.patch.object(Path, "unlink", unlink):
                    code, _, err = self.check("--hook", wanted)
                self.assertEqual(code, 2)
                self.assertIn("vault.py could not be changed (Permission denied)", err)
                self.assertEqual(self.hook(wanted), state)
        self.assertFalse(script.parent.parent.exists())

    def test_a_setting_that_git_did_not_write_is_an_error_and_a_retry_works(self):
        lock = self.clone / ".git" / "config.lock"
        steps = (("decline", "missing", "declined"), ("install", "declined", "installed"), ("decline", "outdated", "kept"), ("remove", None, "missing"))
        for wanted, before, after in steps:
            with self.subTest(wanted=wanted, after=after):
                if after == "kept":
                    self.install_older()
                lock.touch()
                code, out, err = self.check("--hook", wanted)
                lock.unlink()
                self.assertEqual((code, out), (2, ""))
                self.assertIn("git settings could not be changed", err)
                if before:
                    self.assertEqual(self.hook("status"), before)
                self.assertEqual(self.hook(wanted), after)
                self.assertEqual(self.hook("status"), after)
        self.assertNotIn("axiom.", self.git("config", "--local", "--list"))

    def test_a_hook_deleted_by_hand_can_be_added_again(self):
        self.hook("install")
        self.path.unlink()
        self.assertEqual(self.hook("status"), "missing")  # the copies that are left are ours
        self.assertEqual(self.hook("install"), "installed")

    def test_removing_the_hook_deletes_only_what_it_added(self):
        own = [self.clone / ".git" / "axiom" / name for name in ("local.txt", "scripts/local.py")]
        for path in own:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("mine\n", encoding="utf-8")
        self.hook("install")
        self.assertEqual(self.hook("remove"), "missing")
        self.assertEqual(sorted(p for p in (self.clone / ".git" / "axiom").rglob("*") if p.is_file()), sorted(own))

    def test_a_vault_outside_the_repo_keeps_its_full_path(self):
        self.hook("install")
        self.assertEqual(self.git("config", "axiom.vault").strip(), self.root.as_posix())

    def test_the_commit_is_made_when_the_vault_is_gone(self):
        self.hook("install")
        self.git("config", "axiom.vault", str(self.root / "gone"))
        said = self.git("commit", "--allow-empty", "-m", "Still made")
        self.assertIn("were not checked", said)
        self.assertEqual(self.git("log", "-1", "--format=%s").strip(), "Still made")

    def test_a_hook_or_a_hooks_folder_that_is_there_is_left_alone(self):
        own = "#!/bin/sh\necho mine\n"
        self.path.parent.mkdir(exist_ok=True)
        self.path.write_text(own, encoding="utf-8", newline="\n")
        for wanted in ("install", "remove", "decline"):
            self.assertEqual(self.hook(wanted), "other")
            self.assertEqual(self.path.read_text(encoding="utf-8"), own)
        self.path.unlink()
        self.path.mkdir()  # a folder by that name is not ours either
        self.assertEqual(self.hook("install"), "other")
        self.path.rmdir()
        self.git("config", "core.hooksPath", ".husky")
        self.assertEqual(self.hook("install"), "other")
        self.assertFalse(self.path.exists() or (self.clone / ".husky").exists())

    def link(self, path: Path, target: Path) -> None:
        if os.name == "nt" and target.is_dir():  # a junction needs no special right, and is_symlink() does not see it
            subprocess.run(["cmd", "/c", "mklink", "/J", str(path), str(target)], check=True, capture_output=True)
            return
        try:
            path.symlink_to(target)
        except OSError as exc:  # Windows asks for a right that most accounts do not have
            self.skipTest(f"no symbolic links here: {exc}")

    def test_a_linked_hook_is_left_alone(self):
        shared = self.root.parent / "shared-post-commit"
        self.path.parent.mkdir(exist_ok=True)
        self.link(self.path, shared)
        for there in (False, True):  # first a broken link, then a link to the very text that install writes
            if there:
                shared.write_text(vault.HOOK_TEXT, encoding="utf-8", newline="\n")
            for wanted in ("status", "install", "decline", "remove"):
                with self.subTest(there=there, wanted=wanted):
                    self.assertEqual(self.hook(wanted), "other")
                    self.assertTrue(self.path.is_symlink())
                    self.assertEqual(shared.exists(), there)

    def test_a_linked_hooks_folder_is_left_alone(self):
        shared = self.root.parent / "shared-hooks"
        shared.mkdir()
        if self.path.parent.exists():
            self.path.parent.rename(self.root.parent / "old-hooks")
        self.link(self.path.parent, shared)
        self.assertEqual(self.hook("install"), "other")
        self.assertEqual(list(shared.iterdir()), [])
        (shared / "post-commit").write_text(vault.HOOK_TEXT, encoding="utf-8", newline="\n")
        self.assertEqual(self.hook("remove"), "other")
        self.assertTrue((shared / "post-commit").exists())

    def test_a_linked_axiom_folder_is_left_alone(self):
        shared = self.root.parent / "shared-axiom"
        (shared / "scripts").mkdir(parents=True)
        (shared / "scripts" / "vault.py").write_text("mine\n", encoding="utf-8")
        self.link(self.clone / ".git" / "axiom", shared)
        for wanted in ("status", "install", "remove"):
            self.assertEqual(self.hook(wanted), "other")
        self.assertEqual([p.name for p in shared.rglob("*") if p.is_file()], ["vault.py"])
        self.assertEqual((shared / "scripts" / "vault.py").read_text(encoding="utf-8"), "mine\n")
        self.assertFalse(self.path.exists())

    def test_a_no_is_remembered_and_a_later_yes_still_works(self):
        self.assertEqual(self.hook("decline"), "declined")
        self.assertEqual(self.hook("status"), "declined")
        self.assertEqual(self.hook("install"), "installed")
        self.assertEqual(self.hook("remove"), "missing")
        self.assertFalse(self.path.exists())

    def test_it_is_not_added_where_it_could_not_work(self):
        tree = self.root.parent / "a tree"
        self.git("worktree", "add", "-q", "--detach", str(tree))
        for python_in in (self.clone, tree):
            for installed_from in (self.clone, tree):
                with self.subTest(python_in=python_in.name, installed_from=installed_from.name), \
                        mock.patch.object(vault, "hook_python", lambda: python_in.resolve() / "tools" / "python"):
                    code, _, err = self.check("--hook", "install", cwd=installed_from)
                    self.assertEqual(code, 2)
                    self.assertIn("inside the repo", err)
        self.git("remote", "set-url", "origin", "https://github.com/example/unknown")
        self.assertEqual(self.check("--hook", "install")[0], vault.NO_MATCH)
        self.assertEqual(self.check("--hook", "install", cwd=self.root)[0], 2)
        self.assertFalse(self.path.exists())


class OneProject(ProjectVault):
    """The repo in ``work``, ``tasks``, and ``close --pending``, and one project with ``--project``."""

    def setUp(self):
        super().setUp()
        self.charters()
        self.settings([self.REPORTS, self.PORTAL])
        made = "schema: \"2.14.0\"\nsummary: S.\ncreated: 2026-12-10"
        link = lambda name: f'"[[{name}]]"' if name else ""  # noqa: E731
        note(self.root, "50-designs/screens/screens.md", f"type: design\nstatus: accepted\nprojects: [portal]\n{made}")
        note(self.root, "50-designs/screens/screens.one.md", f'type: part\nstatus: accepted\nparent: "[[screens]]"\n{made}')
        note(self.root, "50-designs/shared/shared.md", f"type: design\nstatus: accepted\n{made}")
        for name, epic, repo, order, status in (
            ("new-column", "api-epic", "reports-api", 1, "in-progress"), ("new-page", "web-epic", "portal-web", 2, "ready"),
            ("loose-page", "", "portal-web", 3, "proposed"), ("no-repo", "", "", 4, "proposed"), ("old-page", "web-epic", "portal-web", 5, "closed"),
        ):
            note(self.root, f"55-changes/{name}/{name}.md",
                 f'type: change\nstatus: {status}\nparent: "[[shared]]"\nepic: {link(epic)}\norder: {order}\nrepo: {repo}\n{made}')
        for epic in ("api-epic", "web-epic"):
            note(self.root, f"55-changes/{epic}/{epic}.md", f'type: epic\nstatus: in-progress\nparent: "[[shared]]"\n{made}')
        for change in ("new-column", "new-page"):
            note(self.root, f"55-changes/{change}/tasks/{change}.t1-step.md", f'type: task\nstatus: todo\norder: 1\norigin: plan\nparent: "[[{change}]]"\n{made}')

    def names(self, *argv: str) -> set[str]:
        return {line.split(" | ")[0] for line in run(self.root, "index", *argv)[1].splitlines()}

    def test_the_repo_is_shown_when_there_is_more_than_one(self):
        self.assertIn("  C1 new-column | in-progress | repo reports-api | 0 of 1 done", run(self.root, "work", "shared")[1])
        self.assertIn("  C4 no-repo | proposed | repo - | ", run(self.root, "work", "shared")[1])
        self.assertTrue(run(self.root, "tasks", "new-column")[1].splitlines()[0].endswith(" Repo reports-api."))
        self.assertIn("new-page | ready | repo portal-web | pr -", run(self.root, "close", "--pending")[1])

    def test_with_one_repo_nothing_new_is_printed(self):
        for settings in ({"projects": [self.REPORTS]}, {"repo": "https://github.com/example/reports-api"}):
            self.settings(**settings)
            for argv in (("work", "shared"), ("tasks", "new-column"), ("close", "--pending")):
                with self.subTest(argv=argv):
                    self.assertNotIn("repo ", run(self.root, *argv)[1].casefold().replace("no-repo", ""))

    def test_work_shows_one_project(self):
        for argv in (("work", "shared", "--project", "portal"), ("work", "--project", "portal")):
            with self.subTest(argv=argv):
                code, out, _ = run(self.root, *argv)
                self.assertEqual(code, 0)
                for name in ("new-column", "api-epic"):
                    self.assertNotIn(name, out)
                for name in ("C2 new-page", "Epic web-epic", "No epic", "C3 loose-page", "C4 no-repo"):  # one with no repo may be its own
                    self.assertIn(name, out)
        self.assertTrue(out.startswith("portal: project. 3 open change(s) in 1 epic(s), 2 in none."), out)
        self.assertNotIn("old-page", out)
        self.assertIn("0 change(s) of portal", run(self.root, "work", "api-epic", "--project", "portal")[1])

    def test_index_keeps_what_covers_every_project(self):
        found = self.names("--project", "reports", "--tasks")
        self.assertLessEqual({"new-column", "new-column.t1-step", "api-epic", "shared", "reports-charter", "no-repo"}, found)
        self.assertFalse({"new-page", "new-page.t1-step", "web-epic", "screens", "screens.one", "portal-charter"} & found, found)
        self.assertLessEqual({"screens", "screens.one", "shared", "portal-charter"}, self.names("--project", "portal"))

    def test_an_unknown_project_or_no_note_at_all_is_refused(self):
        for argv in (("work", "--project", "nobody"), ("index", "--project", "nobody")):
            code, _, err = run(self.root, *argv)
            self.assertEqual((code, err.strip()), (2, "no project is named 'nobody'. This vault has reports, portal."))
        self.assertEqual(run(self.root, "work")[0], 2)


class RepoOnAChange(ProjectVault):
    """From 2.14.0 a change names its repo, and a rule or a design may name the projects it covers."""

    NEW = vault.TEMPLATE_VERSION["change"]

    def two_projects(self) -> None:
        self.charters()
        self.settings([self.REPORTS, self.PORTAL])

    def change_in(self, repo: str = "", pr: str = "", status: str = "ready", stamp: str = NEW) -> list[str]:
        self.change(status=status, stamp=stamp, extra=f'changes:\n  - "[[validate.experience]]"\nado: [1001]\nrepo: {repo}\npr: {pr}')
        return [line for line in self.findings() if "repo" in line or "pull request" in line]

    def test_a_repo_that_is_not_in_the_settings_is_an_error_on_any_change(self):
        self.two_projects()
        closed = sorted(vault.CHANGE_CLOSED)[0]
        for status in ("proposed", "ready", closed):
            with self.subTest(status=status):
                (line,) = [x for x in self.change_in("reports", status=status) if "release note" not in x]
                self.assertTrue(line.startswith("ERROR") and "repo 'reports' is not in _meta/vault.json, which lists portal-web, reports-api" in line, line)
        self.settings(repo="https://github.com/example/reports-api")
        self.assertIn("which lists reports-api", self.change_in("portal-web")[0])

    def test_an_open_change_with_no_repo_is_an_error_when_the_vault_has_several(self):
        self.two_projects()
        (line,) = self.change_in()
        self.assertTrue(line.startswith("ERROR") and "names no repo, and this vault has 2; set 'repo' to one of portal-web, reports-api" in line, line)
        self.assertEqual(self.change_in(status="dropped"), [])
        self.assertEqual(self.change_in(stamp="2.12.0"), [])  # made before the rule
        self.settings([self.REPORTS])
        self.assertEqual(self.change_in(), [])

    def test_a_closed_change_with_no_repo_is_a_warning_when_the_vault_has_several(self):
        self.two_projects()
        self.verify_part()
        self.release()
        self.closed()
        path = self.root / "55-changes/missing-objects/missing-objects.md"
        self.assertEqual(self.findings(), [])  # closed under 2.7.0
        path.write_text(path.read_text(encoding="utf-8").replace('schema: "2.7.0"', f'schema: "{self.NEW}"'), encoding="utf-8")
        (line,) = self.findings()
        self.assertTrue(line.startswith("WARN") and "names no repo; set 'repo' to the one it merged in (portal-web, reports-api)" in line, line)

    def test_a_pull_request_in_another_repo_is_an_error(self):
        azure = {**self.PORTAL, "repos": [{"name": "portal-web", "url": "https://dev.azure.com/org/Team%20One/_git/portal-web"}]}
        self.charters()
        self.settings([self.REPORTS, azure])
        for repo, pr in (
            ("reports-api", ""), ("reports-api", "12"), ("reports-api", "https://github.com/Example/reports-api/pull/12"),
            ("reports-api", "https://github.com/example/reports-api/pull/12/files"),
            ("portal-web", "https://dev.azure.com/org/Team%20One/_git/portal-web/pullrequest/12"),
            ("portal-web", "https://org.visualstudio.com/DefaultCollection/Team%20One/_git/portal-web/pullrequest/12?_a=files"),
        ):
            with self.subTest(right=pr):
                self.assertEqual(self.change_in(repo, pr), [])
        for repo, pr in (
            ("reports-api", "https://github.com/example/portal-web/pull/12"), ("reports-api", "https://github.com/other/reports-api/pull/12"),
            ("portal-web", "https://dev.azure.com/org/Team%20Two/_git/portal-web/pullrequest/12"),
            ("portal-web", "https://github.com/example/portal-web/pull/12"),
        ):
            with self.subTest(wrong=pr):
                (line,) = self.change_in(repo, pr)
                self.assertTrue(line.startswith("ERROR") and "its pull request is in " in line, line)

    def test_an_empty_repo_is_checked_against_the_only_one(self):
        right, wrong = "https://github.com/example/reports-api/pull/12", "https://github.com/example/portal-web/pull/12"
        self.charters("reports-charter")
        for settings in ({"projects": [self.REPORTS]}, {"repo": "https://github.com/example/reports-api"}):
            with self.subTest(settings=settings):
                self.settings(**settings)
                self.assertEqual(self.change_in("", right), [])
                (line,) = self.change_in("", wrong)
                self.assertTrue(line.startswith("ERROR") and "its pull request is in github.com/example/portal-web" in line, line)

    def test_every_form_of_one_address_is_the_same_repo(self):
        for forms in (
            ("https://github.com/o/r", "https://github.com/o/r.git", "git@github.com:o/r.git", "ssh://git@github.com/o/r.git", "ssh://git@ssh.github.com:443/o/r.git", "https://www.github.com/O/R/", "https://github.com/o/r/tree/main"),
            ("https://dev.azure.com/o/p/_git/r", "https://o@dev.azure.com/o/p/_git/r", "git@ssh.dev.azure.com:v3/o/p/r",
             "https://o.visualstudio.com/p/_git/r", "o@vs-ssh.visualstudio.com:v3/o/p/r"),
            ("https://dev.azure.com/o/_git/r", "https://dev.azure.com/o/r/_git/r"),
            ("https://git.example.com:8443/o/r", "https://git.example.com/o/r/-/merge_requests/3"),
        ):
            self.assertEqual(len({vault.repo_address(url) for url in forms}), 1, [vault.repo_address(url) for url in forms])
        for text in ("", "12", "PR 12", "o/r"):
            self.assertEqual(vault.repo_address(text), "", text)

    def test_a_project_that_is_not_in_the_settings_is_an_error_on_any_note(self):
        self.two_projects()
        for kind, rel in (("requirement", "30-requirements/REQ-001-fast.md"), ("principle", "40-principles/plain.md"),
                          ("design", "50-designs/big/big.md"), ("decision", "60-decisions/ADR-001-one.md")):
            for names, bad in (("[]", []), ("[reports, portal]", []), ("[reports, portals]", ["portals"])):
                with self.subTest(kind=kind, projects=names):
                    note(self.root, rel, f'type: {kind}\nschema: "{self.NEW}"\nstatus: draft\nsummary: S.\ncreated: 2026-12-10\nprojects: {names}')
                    found = [line for line in self.errors() if "is not in _meta/vault.json" in line]
                    self.assertEqual([f"project '{name}'" in line for line, name in zip(found, bad, strict=True)], [True] * len(bad))
            (self.root / rel).unlink()

    def old_changes(self) -> dict[str, Path]:
        """An open change, a finished one, a dropped one, and one that already names a repo."""
        closed = sorted(vault.CHANGE_CLOSED)[0]
        return {
            slug: note(self.root, f"55-changes/{slug}/{slug}.md", f'type: change\nschema: "2.12.0"\nstatus: {status}\nsummary: S.\ncreated: 2026-12-10{extra}')
            for slug, status, extra in (("going", "in-progress", ""), ("shipped", closed, "\nrepo:"), ("gone", "dropped", ""), ("named", "ready", "\nrepo: elsewhere"))
        }

    def test_migrate_fills_the_only_repo_on_every_change_and_changes_nothing_else(self):
        self.settings(repo="https://github.com/example/reports-api")
        notes = self.old_changes()
        before = {slug: path.read_text(encoding="utf-8") for slug, path in notes.items()}
        dry = run(self.root, "migrate", "--dry-run")[1]
        self.assertEqual(before, {slug: path.read_text(encoding="utf-8") for slug, path in notes.items()})
        self.assertIn(f"[DRY] would migrate 55-changes/going/going.md: 2.12.0 -> {self.NEW} (adds repo, repo is reports-api)", dry)
        for slug in ("shipped", "gone"):
            self.assertIn(f"[DRY] would migrate 55-changes/{slug}/{slug}.md: keeps 2.12.0 (repo is reports-api)", dry)
        run(self.root, "migrate")
        for slug in ("shipped", "gone"):
            lines = [line for line in notes[slug].read_text(encoding="utf-8").splitlines() if not line.startswith("repo:")]
            self.assertEqual(lines, [line for line in before[slug].splitlines() if not line.startswith("repo:")])
            self.assertEqual(notes[slug].read_text(encoding="utf-8").count('repo: "reports-api"'), 1)
        self.assertIn('repo: "reports-api"', notes["going"].read_text(encoding="utf-8"))
        self.assertIn("repo: elsewhere", notes["named"].read_text(encoding="utf-8"))  # never replaced
        self.assertIn("Every note is current.", run(self.root, "migrate")[1])

    def test_migrate_fills_no_repo_when_the_vault_has_none_or_several(self):
        self.charters()
        for settings in ({}, {"projects": [self.REPORTS, self.PORTAL]}):
            with self.subTest(settings=settings):
                self.settings(**settings)
                notes = self.old_changes()
                shipped = notes["shipped"].read_bytes()
                run(self.root, "migrate")
                self.assertEqual(notes["shipped"].read_bytes(), shipped)
                self.assertRegex(notes["going"].read_text(encoding="utf-8"), r"(?m)^repo:$")


class FolderMoves(ClosedVault):
    """ADR-022: update adds the numbered folders; migrate moves notes out of 1-product/, 2-work/ and 3-record/."""

    def old_layout(self) -> None:
        """Put the notes where schema 2.6.0 and 2.7.0 kept them, as an older vault has them."""
        self.change()
        self.task(1, "todo")
        self.release()
        moves = {"45-capabilities": "1-product/capabilities", "55-changes/missing-objects/missing-objects-release.md": "3-record/releases/missing-objects-release.md", "55-changes": "2-work"}
        for new, old in moves.items():
            src, dst = self.root / new, self.root / old
            dst.parent.mkdir(parents=True, exist_ok=True)
            src.rename(dst)  # the whole folder goes, as in a vault older than 2.8.0

    def files(self) -> set[str]:
        return {p.relative_to(self.root).as_posix() for p in self.root.rglob("*.md") if not p.relative_to(self.root).as_posix().startswith(("_meta", "20-lexicon/universal", "90-views"))}

    def test_a_new_vault_has_both_folders_and_none_of_the_old_ones(self):
        for folder in ("45-capabilities", "55-changes"):
            self.assertTrue((self.root / folder).is_dir(), folder)
        for folder in ("1-product", "2-work", "3-record"):
            self.assertFalse((self.root / folder).exists(), folder)

    def test_update_adds_a_missing_folder(self):
        (self.root / "45-capabilities").rename(self.root / "spare")
        (self.root / "55-changes").rename(self.root / "spare2")
        out = run(self.root, "update", "--dry-run")[1]
        self.assertIn("[DRY] would add     45-capabilities/ (folder)", out)
        self.assertFalse((self.root / "45-capabilities").exists())
        out = run(self.root, "update")[1]
        self.assertIn("add     55-changes/ (folder)", out)
        self.assertTrue((self.root / "45-capabilities").is_dir() and (self.root / "55-changes").is_dir())

    def test_a_dry_run_lists_each_move_and_changes_nothing(self):
        self.old_layout()
        before = self.files()
        code, out, _ = run(self.root, "migrate", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("[DRY] would move    1-product/capabilities/validate/validate.md -> 45-capabilities/validate/validate.md", out)
        self.assertIn("[DRY] would move    2-work/missing-objects/tasks/missing-objects.t1-step.md -> 55-changes/missing-objects/tasks/missing-objects.t1-step.md", out)
        self.assertIn("[DRY] would move    3-record/releases/missing-objects-release.md -> 55-changes/missing-objects/missing-objects-release.md", out)
        self.assertEqual(before, self.files())

    def test_migrate_moves_every_note_removes_the_old_folders_and_lints_clean_of_folder_findings(self):
        self.old_layout()
        code, out, _ = run(self.root, "migrate")
        self.assertEqual(code, 0, out)
        self.assertTrue({"45-capabilities/validate/validate.md", "45-capabilities/validate/validate.experience.md",
                         "55-changes/missing-objects/missing-objects.md", "55-changes/missing-objects/tasks/missing-objects.t1-step.md",
                         "55-changes/missing-objects/missing-objects-release.md"} <= self.files(), self.files())
        for folder in ("1-product", "2-work", "3-record"):
            self.assertFalse((self.root / folder).exists(), folder)
        self.assertIn("removed 3-record/ (empty)", out)
        self.assertFalse([line for line in self.lint()[1] if "folder" in line])

    def test_a_note_already_in_the_new_place_is_left_for_a_person(self):
        self.old_layout()
        note(self.root, "45-capabilities/validate/validate.md", "type: capability\nstatus: draft\nsummary: Mine.\ncreated: 2026-12-10")
        out = run(self.root, "migrate")[1]
        self.assertIn("skip    1-product/capabilities/validate/validate.md: 45-capabilities/validate/validate.md already exists; move it by hand", out)
        self.assertTrue((self.root / "1-product/capabilities/validate/validate.md").exists())

    def test_a_change_in_an_old_folder_is_moved_as_it_is_never_rewritten(self):
        """The change-request step is for 10-project/; a change in 2-work/ only changes folder."""
        self.old_layout()
        old = self.root / "2-work/missing-objects/missing-objects.md"
        before = old.read_bytes()
        out = run(self.root, "migrate", "--dry-run")[1]
        self.assertNotIn("rewritten", out)
        (self.root / "55-changes/missing-objects").mkdir(parents=True)
        (self.root / "55-changes/missing-objects/missing-objects.md").write_text("mine\n", encoding="utf-8")
        out = run(self.root, "migrate")[1]
        self.assertNotIn("rewritten", out)
        self.assertTrue(old.read_text(encoding="utf-8").endswith(before.decode("utf-8").split("---\n", 2)[2]))  # skipped for a person; body kept

    def test_a_release_away_from_its_change_is_warned_about(self):
        self.change()
        note(self.root, "55-changes/missing-objects-release.md",
             f'type: release\nschema: "{vault.TEMPLATE_VERSION["release"]}"\nstatus: recorded\nsummary: Listed.\nparent: "[[missing-objects]]"\ncreated: 2026-12-10')
        self.assertIn("WARN  55-changes/missing-objects-release.md: a release note sits in its change's folder, 55-changes/missing-objects/",
                      self.lint()[1])


    def test_the_release_template_is_new_enough_for_the_folder_rule(self):
        """A rule checks only notes stamped at or after it; the close stamps release notes from the template."""
        since = vault.SCHEMA["rules"]["release-beside-change"]["since"]
        self.assertGreaterEqual(vault.version_tuple(vault.TEMPLATE_VERSION["release"]), vault.version_tuple(since))

    def release_in_old_folder(self, parent: str, name: str = "missing-objects-release.md") -> Path:
        return note(self.root, f"3-record/releases/{name}",
                    f'type: release\nschema: "2.7.0"\nstatus: recorded\nsummary: Listed.\nparent: {parent}\ncreated: 2026-12-10')

    def test_a_release_goes_to_the_folder_of_the_change_it_names_however_the_link_is_written(self):
        self.old_layout()
        (self.root / "3-record/releases/missing-objects-release.md").unlink()
        self.release_in_old_folder('"[[missing-objects.md]]"', "a-release.md")
        self.release_in_old_folder('"[[Missing-Objects|the change]]"', "b-release.md")
        code, out, _ = run(self.root, "migrate")
        self.assertEqual(code, 0, out)
        for name in ("a-release.md", "b-release.md"):
            self.assertTrue((self.root / "55-changes/missing-objects" / name).is_file(), out)
        self.assertFalse(any(p.is_dir() for p in self.root.rglob("*.md")))
        self.assertEqual(run(self.root, "lint")[0], 0)

    def test_a_release_whose_change_is_not_found_is_left_for_a_person(self):
        self.old_layout()
        self.release_in_old_folder('"[[ghost-change]]"', "ghost-release.md")
        out = run(self.root, "migrate")[1]
        self.assertIn("skip    3-record/releases/ghost-release.md: its parent change was not found; move it by hand", out)
        self.assertFalse((self.root / "55-changes/ghost-change").exists())
        self.assertTrue((self.root / "3-record/releases/ghost-release.md").is_file())

    def test_a_release_stays_with_a_change_that_was_skipped(self):
        self.old_layout()
        note(self.root, "55-changes/missing-objects/missing-objects.md", "type: change\nstatus: proposed\nsummary: Someone else's.\ncreated: 2026-12-10")
        for args in (("migrate", "--dry-run"), ("migrate",)):
            out = run(self.root, *args)[1]
            self.assertIn("skip    3-record/releases/missing-objects-release.md: its change stays in 2-work/missing-objects/; move it by hand", out)
        self.assertTrue((self.root / "3-record/releases/missing-objects-release.md").is_file())
        self.assertFalse((self.root / "55-changes/missing-objects/missing-objects-release.md").exists())
        self.assertIn("skip    2-work/missing-objects/tasks/missing-objects.t1-step.md: its change stays in 2-work/missing-objects/; move it by hand", out)
        self.assertFalse((self.root / "55-changes/missing-objects/tasks").exists())  # its tasks stay with it

    def test_system_files_stay_out_and_the_dry_run_counts_what_the_run_moves(self):
        self.old_layout()
        for folder in ("2-work", "3-record/releases", "1-product/capabilities"):
            (self.root / folder / ".DS_Store").write_bytes(b"x")
        dry = run(self.root, "migrate", "--dry-run")[1]
        self.assertNotIn(".DS_Store", dry)
        real = run(self.root, "migrate")[1]
        self.assertNotIn(".DS_Store", real)
        count = lambda out: next(line for line in out.splitlines() if "to a new folder" in line).split()[0]  # noqa: E731
        self.assertEqual(count(dry), count(real))
        self.assertEqual(count(real), "5")
        self.assertFalse((self.root / "55-changes/.DS_Store").exists())
        for folder in ("1-product", "2-work", "3-record"):
            self.assertFalse((self.root / folder).exists(), folder)

    def test_a_note_of_another_type_and_a_file_beside_a_release_are_left_for_a_person(self):
        self.old_layout()
        note(self.root, "2-work/stray.md", "type: research\nstatus: draft\nsummary: Stray.\ncreated: 2026-12-10")
        (self.root / "3-record/releases/img").mkdir()
        (self.root / "3-record/releases/img/diagram.png").write_bytes(b"png")
        out = run(self.root, "migrate")[1]
        self.assertIn("skip    2-work/stray.md: a research note belongs in 70-research/; move it by hand", out)
        self.assertIn("skip    3-record/releases/img/diagram.png: not a note, and it has no change to sit beside; move it by hand", out)
        self.assertFalse((self.root / "55-changes/img").exists())
        self.assertTrue((self.root / "2-work/stray.md").is_file())


class DecisionsSayWhatChanges(TempVault):
    """agreement-shows-losses: an accepted decision made from the 2.10.0 template says what changes for people."""

    def decision(self, status: str, body: str) -> None:
        stamp = vault.TEMPLATE_VERSION["decision"]
        note(self.root, "60-decisions/ADR-009-move-reports.md",
             f'type: decision\nschema: "{stamp}"\nid: ADR-009\nstatus: {status}\nsummary: Move reports.\nowner: Alex\ncreated: 2026-12-10', body)

    def warned(self) -> bool:
        return any("'What changes for you' is empty" in line for line in self.lint()[1])

    def test_an_accepted_decision_with_the_template_prompts_unfilled_warns(self):
        self.decision("accepted", "## TL;DR\n- Decision: move.\n\n## What changes for you\n- Who notices:\n- What they lose or see move:\n- What they must redo:\n")
        self.assertTrue(self.warned())

    def test_a_filled_section_or_nothing_written_out_passes(self):
        self.decision("accepted", "## What changes for you\n- Who notices: the report readers.\n- What they lose or see move: the reports move to 70-research.\n- What they must redo:\n")
        self.assertFalse(self.warned())
        self.decision("accepted", "## What changes for you\nNothing.\n")
        self.assertFalse(self.warned())

    def test_a_proposed_decision_or_one_without_the_section_is_not_checked(self):
        self.decision("proposed", "## What changes for you\n- Who notices:\n")
        self.assertFalse(self.warned())
        self.decision("accepted", "## TL;DR\n- Decision: move.\n")
        self.assertFalse(self.warned())

    def test_the_template_has_the_section(self):
        text = (ASSETS / "managed/_meta/templates/decision.md").read_text(encoding="utf-8")
        self.assertIn("## What changes for you", text)


class ReviewedPartial(TempVault):
    """agreement-shows-losses: a note accepted without a line-by-line review says so, and the review queue lists it."""

    def test_reviewed_takes_full_or_partial_and_may_be_left_out(self):
        self.design("big-thing", "accepted")
        path = self.root / "50-designs/big-thing/big-thing.md"
        text = path.read_text(encoding="utf-8")
        for value, ok in (("partial", True), ("full", True), ("maybe", False)):
            path.write_text(text.replace("status: accepted", f"status: accepted\nreviewed: {value}"), encoding="utf-8")
            with self.subTest(value=value):
                self.assertEqual(not any("reviewed 'maybe'" in line for line in self.lint()[1]), ok)
        path.write_text(text, encoding="utf-8")
        self.assertFalse([line for line in self.lint()[1] if "reviewed" in line])

    def test_the_change_template_asks_what_changes_and_what_each_decision_changes(self):
        template = (ASSETS / "managed/_meta/templates/change.md").read_text(encoding="utf-8")
        self.assertIn("**What changes for you:**", template)
        self.assertIn("one line per note in `decided_by`", template)

    def test_the_review_queue_lists_a_partial_review(self):
        view = (ASSETS / "managed/90-views/review-queue.base").read_text(encoding="utf-8")
        self.assertIn('reviewed == "partial"', view)

class Lint(TempVault):
    def warnings(self) -> list[str]:
        return [line for line in self.lint()[1] if line.startswith("WARN")]

    def test_names_must_follow_the_schema(self):
        note(self.root, "60-decisions/2026-12-02-dated.md", "type: decision\nstatus: draft\nsummary: A decision.")
        self.design()
        folder = "50-designs/big-thing"
        note(self.root, f"{folder}/stray-part.md", 'type: part\nstatus: draft\nsummary: A part.\nparent: "[[big-thing]]"')
        note(self.root, f"{folder}/history.md", 'type: log\nparent: "[[big-thing]]"')
        note(self.root, "50-designs/other/not-the-folder.md", "type: design\nstatus: draft\nsummary: A design.")
        text = "\n".join(self.warnings())
        self.assertIn("2026-12-02-dated.md: date in the name", text)
        self.assertIn("stray-part.md: a part is named big-thing.{part-slug}.md", text)
        self.assertIn("history.md: the log is named big-thing.log.md", text)
        self.assertIn("not-the-folder.md: the hub is named after its folder (other.md)", text)

    def test_status_lives_only_in_the_property(self):
        note(
            self.root,
            "70-research/an-audit.md",
            "type: research\nstatus: draft\nsummary: An audit.\ntags: [status/draft]",
            "# An audit\n\n**Status:** Draft\n",
        )
        text = "\n".join(self.warnings())
        self.assertIn("status tag found", text)
        self.assertIn("'**Status:**' line", text)

    def test_an_unprocessed_review_comment_is_warned_about(self):
        note(
            self.root,
            "70-research/a.md",
            "type: research\nstatus: draft\nsummary: An audit.\ntags: [area/vault]",
            "Text.\n\n%% REVIEW: add a number. %%\n\n%% a comment\nover two lines %%\n",
        )
        text = "\n".join(self.warnings())
        self.assertIn("a.md: 2 unprocessed review comment(s)", text)

    def test_an_unclosed_comment_is_warned_about(self):
        note(
            self.root,
            "70-research/a.md",
            "type: research\nstatus: draft\nsummary: An audit.\ntags: [area/vault]",
            "Text. %% REVIEW: forgot to close\n\nMore text.\n\nEven more.\n",
        )
        text = "\n".join(self.warnings())
        self.assertIn("a.md: unclosed %% comment", text)

    def test_a_closed_comment_is_not_called_unclosed(self):
        note(
            self.root,
            "70-research/a.md",
            "type: research\nstatus: draft\nsummary: An audit.\ntags: [area/vault]",
            "Text.\n\n%% REVIEW: closed. %%\n",
        )
        self.assertNotIn("unclosed", "\n".join(self.warnings()))

    def test_a_comment_in_code_a_log_or_an_inbox_note_is_not_open(self):
        note(
            self.root,
            "70-research/a.md",
            "type: research\nstatus: draft\nsummary: An audit.\ntags: [area/vault]",
            "Example:\n\n```text\n%% REVIEW: sample %%\n```\n\nInline `%% X %%` too.\n",
        )
        self.design()
        note(
            self.root,
            "50-designs/big-thing/big-thing.log.md",
            'type: log\nparent: "[[big-thing]]"',
            '| R01 | 2026-12-02 | Added a number | Comment on Goals: "add a number" | Dana |\n',
        )
        note(self.root, "00-inbox/raw.md", "type: inbox", "%% REVIEW: raw words %%\n")
        self.assertNotIn("unprocessed review comment", "\n".join(self.warnings()))

    def test_a_fenced_prompt_block_does_not_use_the_word_budget(self):
        prompt = " ".join(["word"] * 2000)
        note(
            self.root,
            "70-research/a.md",
            "type: research\nstatus: draft\nsummary: An audit.\ntags: [area/vault]",
            f"Short text.\n\n```prompt\n{prompt}\n```\n",
        )
        self.assertNotIn("budget", "\n".join(self.warnings()))

    def test_tags_are_areas_from_vault_json(self):
        note(self.root, "70-research/a.md", "type: research\nstatus: draft\nsummary: An audit.\ntags: [area/vault, area/unknown, topic]")
        text = "\n".join(self.warnings())
        self.assertIn("tag 'area/unknown' is not an area", text)
        self.assertIn("tag 'topic' is not an area", text)
        self.assertNotIn("'area/vault'", text)

    def test_links_are_by_name_and_a_view_embed_is_allowed(self):
        self.design()
        note(
            self.root,
            "70-research/a.md",
            'type: research\nstatus: draft\nsummary: An audit.\nrelated: ["[[50-designs/big-thing/big-thing]]"]',
            "See [[50-designs/big-thing/big-thing]] and ![[90-views/designs.base#Active]] and [[big-thing]].\n",
        )
        warnings = self.warnings()
        self.assertEqual(sum("uses a path; link by note name" in w for w in warnings), 2)
        self.assertFalse(any("90-views" in w for w in warnings))

    def test_an_avoid_word_is_flagged_with_the_preferred_term(self):
        note(self.root, "70-research/a.md", "type: research\nstatus: draft\nsummary: An audit.", "The umbrella doc is long.\n")
        self.assertTrue(any("uses 'umbrella doc'; lexicon says use [[hub]]" in w for w in self.warnings()))

    def test_errors_fail_the_run(self):
        note(self.root, "60-decisions/a-design.md", "type: design\nstatus: wip\n")
        code, lines = self.lint()
        self.assertEqual(code, 1)
        text = "\n".join(lines)
        for expected in ("belongs in 50-designs/", "status 'wip' not in", "missing summary"):
            self.assertIn(expected, text)

    def test_a_schema_version_mismatch_is_a_warning(self):
        path = self.root / "_meta" / "vault.json"
        config = json.loads(path.read_text(encoding="utf-8"))
        config["schemaVersion"] = "2.0.0"
        path.write_text(json.dumps(config), encoding="utf-8")
        self.assertTrue(any("schema 2.0.0" in w and "run vault-update" in w for w in self.warnings()))


class Lexicon(TempVault):
    def term(self, name: str, avoid: str, extra: str = "", status: str = "accepted") -> None:
        note(
            self.root,
            f"20-lexicon/{name}.md",
            f"type: term\nstatus: {status}\nsummary: A project term.\nscope: project\naliases: []\navoid: {avoid}\n{extra}",
            f"# {name}\n\n**Means:** A thing.\n",
        )

    def audit(self, body: str) -> None:
        note(self.root, "70-research/an-audit.md", "type: research\nstatus: draft\nsummary: An audit.", body)

    def warnings(self) -> str:
        return "\n".join(line for line in run(self.root, "lint")[1].splitlines() if line.startswith("WARN"))

    def test_a_project_term_that_supersedes_a_universal_one_lifts_its_avoid_words(self):
        self.audit("The umbrella doc is long.\n")
        self.assertIn("uses 'umbrella doc'; lexicon says use [[hub]]", self.warnings())
        self.term("overview", '["summary page"]', 'supersedes: ["[[hub]]"]')
        warnings = self.warnings()
        self.assertNotIn("umbrella doc", warnings)
        self.audit("The summary page is long.\n")
        self.assertIn("uses 'summary page'; lexicon says use [[overview]]", self.warnings())

    def test_a_dropped_or_superseded_replacement_does_not_lift_the_universal_words(self):
        self.audit("The umbrella doc is long.\n")
        for status in ("dropped", "superseded"):
            with self.subTest(status=status):
                self.term("overview", '["summary page"]', 'supersedes: ["[[hub]]"]', status=status)
                self.assertIn("uses 'umbrella doc'; lexicon says use [[hub]]", self.warnings())

    def test_a_note_saved_with_a_byte_order_mark_keeps_its_properties(self):
        path = self.root / "70-research" / "bom.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\xef\xbb\xbf" + "---\ntype: research\nstatus: draft\nsummary: An audit.\n---\n\nThe umbrella doc.\n".encode("utf-8"))
        code, out, _ = run(self.root, "lint")
        self.assertEqual(code, 0, out)
        self.assertNotIn("bom.md: missing type", out)
        self.assertIn("bom.md:7: uses 'umbrella doc'", run(self.root, "lexcheck", path)[1])

    def test_a_dropped_term_bans_nothing(self):
        self.term("export run", '["data dump"]', status="dropped")
        self.audit("Last night's data dump was late.\n")
        self.assertNotIn("data dump", self.warnings())

    def test_lexcheck_reads_any_file_and_gives_line_numbers(self):
        self.term("export run", '["data dump"]')
        draft = self.root.parent / "draft.md"
        draft.write_text(
            "---\ntitle: x\n---\n\n# Update\n\nThe umbrella doc is done.\n\n```\na data dump in code\n```\n\n"
            "The `data dump` in code stays. The data dump ran late.\n",
            encoding="utf-8",
        )
        code, out, _ = run(self.root, "lexcheck", draft)
        self.assertEqual(code, 0)
        self.assertEqual(
            out.splitlines(),
            [
                "draft.md:7: uses 'umbrella doc'; lexicon says use [[hub]]",
                "draft.md:13: uses 'data dump'; lexicon says use [[export run]]",
                "2 place(s) to fix.",
            ],
        )

    def test_lexcheck_on_clean_text_and_a_missing_file(self):
        clean = self.root.parent / "clean.txt"
        clean.write_text("The hub is short.\n", encoding="utf-8")
        self.assertEqual(run(self.root, "lexcheck", clean)[1].strip(), "No words to replace.")
        self.assertEqual(run(self.root, "lexcheck", self.root.parent / "nope.md")[0], 2)

    def test_a_brief_shows_how_likely_and_how_bad_a_risk_is(self):
        note(
            self.root,
            "10-project/RISK-001-feed-outage.md",
            "type: risk\nid: RISK-001\nstatus: proposed\nsummary: The feed is down at month end.\nlikelihood: high      # low | medium | high\nimpact: medium",
            "# RISK-001\n",
        )
        out = run(self.root, "brief", "--type", "risk")[1]
        self.assertIn("## RISK-001-feed-outage (risk, proposed; likelihood high, impact medium)", out)


def schema_page_facts(text: str) -> dict:
    """What ``_meta/schema.md`` says, in the shape of ``_meta/schema.json``: version, folders, statuses, budgets."""
    section = lambda number: re.search(rf"^## {number}\. .*?\n(.*?)(?=^## |\Z)", text, re.S | re.M).group(1)  # noqa: E731
    folders = {}
    for row in re.findall(r"^\| `(\d+-[a-z]+(?:/[a-z]+)?)/[^`]*`\s*\| ([^|]*)\|", section(1), re.M):
        folders.update({kind: row[0] for kind in re.findall(r"`([a-z]+)`", row[1])})
    status_line = next(line for line in section(4).splitlines() if "→" in line)
    own_lists = [
        (kind, chain.split(" → ") + re.findall(r"`([a-z-]+)`", extra))
        for kind, chain, extra in re.findall(
            r"^An? `([a-z]+)`(?: and its parts have their| has its) own list: `([^`]+)`((?:,? (?:plus|and) `[a-z-]+`)*)", section(4), re.M
        )
    ]
    budgets = {kind: int(words) for kind, words in re.findall(r"`([a-z]+)`(?: hub)? (\d+)", section(6))}
    return {
        "version": re.search(r"^schema_version: (\S+)", text, re.M).group(1),
        "folders": folders,
        "statuses": {word for chunk in re.findall(r"`([^`]+)`", status_line) for word in chunk.split(" → ")},
        "budgets": budgets,
        "own statuses": dict(own_lists),
    }


class Schema(unittest.TestCase):
    """``schema.json`` is what the scripts read; ``schema.md`` is what a person reads. They must agree."""

    def setUp(self):
        self.page = (ASSETS / "managed" / "_meta" / "schema.md").read_text(encoding="utf-8")
        self.data = json.loads((ASSETS / "managed" / "_meta" / "schema.json").read_text(encoding="utf-8"))

    def facts_of_the_data(self) -> dict:
        types = self.data["types"]
        return {
            "version": self.data["schemaVersion"],
            "folders": {kind: spec["folder"] for kind, spec in types.items()},
            "statuses": set(self.data["statuses"]),
            "budgets": {kind: spec["wordBudget"] for kind, spec in types.items() if "wordBudget" in spec},
            "own statuses": {kind: spec["statuses"] for kind, spec in types.items() if "statuses" in spec},
        }

    def test_the_page_and_the_file_agree(self):
        self.assertEqual(schema_page_facts(self.page), self.facts_of_the_data())

    def test_a_change_to_the_page_alone_is_caught(self):
        want = self.facts_of_the_data()
        for old, new in (
            ("schema_version: " + self.data["schemaVersion"], "schema_version: 9.9.9"),
            ("| `60-decisions/`      | `decision` ", "| `65-decisions/`      | `decision` "),
            ("`parked`, `dropped`, `superseded`", "`parked`, `dropped`, `superseded`, `frozen`"),
            ("`decision` 1000", "`decision` 1200"),
        ):
            with self.subTest(change=new):
                self.assertIn(old, self.page)
                self.assertNotEqual(schema_page_facts(self.page.replace(old, new)), want)

    def test_the_status_term_lists_the_same_statuses(self):
        term = (ASSETS / "managed" / "20-lexicon" / "universal" / "status.md").read_text(encoding="utf-8")
        means = re.search(r"^\*\*Means:\*\* .*?: (.*)\.$", term, re.M).group(1)
        self.assertEqual([word.strip() for word in means.split(",")], self.data["statuses"])

    def test_each_skill_names_the_statuses_the_file_gives(self):
        """Skills name statuses in prose, because the names guide the agent. This keeps them equal to the file."""
        skills = PLUGIN / "skills"
        statuses, gate, inactive = self.data["statuses"], set(self.data["gateOpenStatuses"]), set(self.data["inactiveStatuses"])
        candidate = set(statuses) - gate - inactive
        # A UX flow's notes are parts of a design, so its skills name the design statuses only.
        design_gate, design_inactive = gate & set(statuses), inactive & set(statuses)
        ticked = lambda text: set(re.findall(r"`([a-z]+)`", text))  # noqa: E731
        checks = (
            ("design-docs/SKILL.md", r"^(`draft` → .*?)\. The list comes", lambda m: self.assertEqual(
                [w for chunk in re.findall(r"`([a-z]+)`", m.group(1)) for w in [chunk]], statuses)),
            ("vault-impact/SKILL.md", r"Notes that are (.*?) are left out", lambda m: self.assertEqual(ticked(m.group(1)), inactive)),
            ("vault-brief/SKILL.md", r"Closed notes that are (.*?) are left out", lambda m: self.assertEqual(ticked(m.group(1)), inactive)),
            ("ux-flow-trace-check/references/findings.md", r"- \*\*Status\*\* .*?\. (.*?) opens the next stage's gate\. (.*?) stage notes are left out",
             lambda m: self.assertEqual((ticked(m.group(1)), ticked(m.group(2))), (design_gate, design_inactive))),
            ("ux-flow-trace-check/references/findings.md", r"cited by note name\. (.*?) is adopted; (.*?) is a candidate; (.*?) is retired",
             lambda m: self.assertEqual((ticked(m.group(1)), ticked(m.group(2)), ticked(m.group(3))), (design_gate, candidate, design_inactive))),
            ("ux-flow/references/vault-v2.md", r"principle's status is (.*?)\. .*?\. (`\w+` or `\w+`) is retired",
             lambda m: self.assertEqual((ticked(m.group(1)), ticked(m.group(2))), (design_gate, design_inactive))),
        )
        for rel, pattern, check in checks:
            with self.subTest(skill=rel):
                found = re.search(pattern, (skills / rel).read_text(encoding="utf-8"), re.M)
                self.assertIsNotNone(found, f"{rel}: the sentence that names the statuses was not found")
                check(found)

    def test_the_script_holds_what_the_file_says(self):
        self.assertEqual(vault.SCHEMA_VERSION, self.data["schemaVersion"])
        per_type = {s for spec in self.data["types"].values() for s in spec.get("statuses", [])}
        self.assertEqual(vault.STATUSES, set(self.data["statuses"]) | per_type)
        self.assertEqual(set(vault.TYPE_FOLDER), set(self.data["types"]))
        self.assertEqual(vault.NO_SUMMARY_TYPES, {"log", "inbox"})
        self.assertLessEqual(vault.INACTIVE, vault.CLOSED)
        self.assertLessEqual(vault.CLOSED | vault.GATE_OPEN, vault.STATUSES)

    def test_every_rule_names_its_level_and_the_version_that_added_it(self):
        """ADR-020: a rule applies only to notes stamped at or above its ``since``."""
        rules = self.data["rules"]
        self.assertTrue(rules)
        top = vault.version_tuple(self.data["schemaVersion"])
        for rid, rule in rules.items():
            with self.subTest(rule=rid):
                self.assertIn(rule.get("level"), {"error", "warning"})
                self.assertRegex(rule.get("since", ""), r"^\d+\.\d+\.\d+$")
                self.assertLessEqual(vault.version_tuple(rule["since"]), top)
        self.assertRegex(self.data["unstampedVersion"], r"^\d+\.\d+\.\d+$")

    def test_the_script_uses_exactly_the_rules_the_file_names(self):
        source = (PLUGIN / "scripts" / "vault.py").read_text(encoding="utf-8")
        used = set(re.findall(r'\.add\("([a-z-]+)"', source))
        self.assertEqual(used, set(self.data["rules"]))

    def test_the_script_source_lists_no_status_or_folder(self):
        source = (PLUGIN / "scripts" / "vault.py").read_text(encoding="utf-8")
        for word in ("superseded", "parked", "done", "50-designs", "60-decisions"):
            self.assertNotIn(f'"{word}"', source, word)


class SchemaCommand(TempVault):
    def script(self, *argv: str) -> subprocess.CompletedProcess:
        """Run the vault's own copy of vault.py, as a person in the vault would."""
        copy = self.root / "_meta" / "scripts" / "vault.py"
        return subprocess.run([sys.executable, str(copy), str(self.root), *argv], capture_output=True, text=True, check=False)

    def test_schema_prints_each_type_with_its_folder_statuses_and_budget(self):
        code, out, _ = run(self.root, "schema")
        self.assertEqual(code, 0)
        self.assertIn(f"schema {vault.SCHEMA_VERSION}", out)
        self.assertIn("statuses: draft, proposed, accepted, done, parked, dropped, superseded", out)
        self.assertIn("closed (hidden from the default index): done, dropped, superseded", out)
        self.assertIn("design | 50-designs/ | 1500 | type, status, summary", out)
        self.assertIn("inbox | 00-inbox/ | - | type", out)
        for kind in vault.TYPE_FOLDER:
            self.assertRegex(out, rf"(?m)^{kind} \| ")

    def test_the_copy_in_a_vault_reads_the_schema_beside_it(self):
        path = self.root / "_meta" / "schema.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["schemaVersion"] = "2.4.7"
        path.write_text(json.dumps(data), encoding="utf-8")
        done = self.script("schema")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("schema 2.4.7", done.stdout)

    def test_a_missing_or_broken_schema_file_says_to_run_the_update(self):
        path = self.root / "_meta" / "schema.json"
        for damage in ("{ not json", json.dumps({"schemaVersion": "2.4.0"}), None):
            with self.subTest(damage=damage):
                if damage is None:
                    path.unlink()
                else:
                    path.write_text(damage, encoding="utf-8")
                done = self.script("lint")
                self.assertEqual(done.returncode, 2)
                self.assertIn("error: the schema file", done.stderr)
                self.assertIn("run vault-update", done.stderr)
                self.assertNotIn("Traceback", done.stderr)

    def test_importing_the_script_with_no_schema_file_raises_and_does_not_exit(self):
        """Another script that imports vault.py must be able to catch the error; only the program exits."""
        copy = self.root / "_meta" / "scripts" / "vault.py"
        (self.root / "_meta" / "schema.json").unlink()
        spec = importlib.util.spec_from_file_location("vault_with_no_schema", copy)
        module = importlib.util.module_from_spec(spec)
        with self.assertRaises(vault.SchemaError.__mro__[1]) as caught:  # its own SchemaError class, so match on Exception
            spec.loader.exec_module(module)
        self.assertEqual(type(caught.exception).__name__, "SchemaError")
        self.assertIn("run vault-update", str(caught.exception))

    def test_update_adds_the_schema_file_to_a_vault_from_before_it(self):
        path = self.root / "_meta" / "vault.json"
        config = json.loads(path.read_text(encoding="utf-8"))
        config["schemaVersion"] = "2.3.0"
        del config["managed"]["files"]["_meta/schema.json"]
        path.write_text(json.dumps(config), encoding="utf-8")
        (self.root / "_meta" / "schema.json").unlink()
        code, out, err = run(self.root, "update")
        self.assertEqual(code, 0, err)
        self.assertRegex(out, r"(?m)^add +_meta/schema\.json$")
        self.assertIn(f"schema {vault.SCHEMA_VERSION}", out)
        self.assertTrue((self.root / "_meta" / "schema.json").is_file())
        self.assertEqual(self.lint()[0], 0)


class FindVault(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.vault = self.make_vault("my_vault", "my-project")
        self.repo = self.base / "src" / "repo"
        (self.repo / "pkg").mkdir(parents=True)

    def make_vault(self, folder: str, project: str) -> Path:
        vault_folder = self.base / "onedrive" / folder
        (vault_folder / "_meta").mkdir(parents=True)
        (vault_folder / "_meta" / "vault.json").write_text(json.dumps({"project": project}), encoding="utf-8")
        return vault_folder

    def legacy_vault(self) -> Path:
        legacy = self.base / "legacy"
        (legacy / ".obsidian").mkdir(parents=True)
        (legacy / "Designs").mkdir()
        return legacy

    def link_repo(self, vault_entry) -> None:
        (self.repo / ".teamwork").mkdir(exist_ok=True)
        data = {"organization": "o"}
        if vault_entry is not None:
            data["vault"] = vault_entry
        (self.repo / ".teamwork" / "project.json").write_text(json.dumps(data), encoding="utf-8")

    def cli(self, *argv: str, env: dict | None = None, start: Path | None = None) -> tuple[int, list[str], str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = find_vault.main(["--start", str(start or self.repo / "pkg"), *argv], env=env or {})
        return code, out.getvalue().splitlines(), err.getvalue()

    def test_the_path_comes_from_the_environment(self):
        self.link_repo({"name": "my-project"})
        code, lines, _ = self.cli(env={"DESIGN_DOCS_VAULT": str(self.vault)})
        self.assertEqual(code, 0)
        self.assertEqual(
            lines,
            [f"vault: {self.vault}", "layout: v2", "source: environment", "setting: DESIGN_DOCS_VAULT"],
        )

    def test_a_repo_can_name_the_variable_to_read(self):
        self.link_repo({"name": "my-project", "setting": "MY_PROJECT_VAULT"})
        env = {"DESIGN_DOCS_VAULT": str(self.legacy_vault()), "MY_PROJECT_VAULT": str(self.vault)}
        code, lines, _ = self.cli(env=env)
        self.assertEqual(code, 0)
        self.assertEqual(lines[0], f"vault: {self.vault}")
        self.assertEqual(lines[3], "setting: MY_PROJECT_VAULT")

    def test_a_path_to_another_projects_vault_is_refused(self):
        self.link_repo({"name": "my-project"})
        other = self.make_vault("other_vault", "other-project")
        code, lines, err = self.cli(env={"DESIGN_DOCS_VAULT": str(other)})
        self.assertEqual(code, 4)
        self.assertEqual(lines, [])
        self.assertIn("is for the project 'other-project'", err)
        self.assertIn("names the vault 'my-project'", err)

    def test_names_are_not_checked_when_the_repo_names_no_vault(self):
        other = self.make_vault("other_vault", "other-project")
        legacy = self.legacy_vault()
        for entry in (None, {"setting": "DESIGN_DOCS_VAULT"}):
            with self.subTest(vault=entry):
                self.link_repo(entry)
                self.assertEqual(self.cli(env={"DESIGN_DOCS_VAULT": str(other)})[0], 0)
                code, lines, _ = self.cli(env={"DESIGN_DOCS_VAULT": str(legacy)})
                self.assertEqual((code, lines[1]), (0, "layout: v1"))  # a legacy vault still works on its own

    def test_a_legacy_vault_is_refused_when_the_repo_names_a_v2_vault(self):
        # The people who installed before schema v2 have a legacy path in their settings.
        self.link_repo({"name": "my-project"})
        legacy = self.legacy_vault()
        for argv, env in (((), {"DESIGN_DOCS_VAULT": str(legacy)}), (("--vault", str(legacy)), {})):
            with self.subTest(argv=argv):
                code, lines, err = self.cli(*argv, env=env)
                self.assertEqual(code, 4)
                self.assertEqual(lines, [])
                self.assertIn("is a legacy vault", err)
                self.assertIn("names the schema v2 vault 'my-project'", err)
                self.assertIn("axiom-design:vault-init", err)

    def test_a_folder_that_is_not_a_vault_is_never_used(self):
        empty = self.base / "empty"
        empty.mkdir()
        for folder in (empty, self.vault.parent):  # an empty folder, and one level too high
            with self.subTest(folder=folder.name):
                code, lines, err = self.cli(env={"DESIGN_DOCS_VAULT": str(folder)})
                self.assertEqual(code, 3)
                self.assertEqual(lines, [])
                self.assertIn("which is not a design vault", err)

    def test_inside_a_vault_wins_and_is_not_name_checked(self):
        inside = self.vault / "50-designs" / "x"
        inside.mkdir(parents=True)
        other = self.make_vault("other_vault", "other-project")
        code, lines, _ = self.cli(env={"DESIGN_DOCS_VAULT": str(other)}, start=inside)
        self.assertEqual(code, 0)
        self.assertEqual(lines[0], f"vault: {self.vault}")
        self.assertEqual(lines[2], "source: working folder")

    def test_not_found_says_which_key_to_set_and_which_vault_the_repo_uses(self):
        self.link_repo({"name": "my-project", "setting": "MY_PROJECT_VAULT"})
        for env, expected in (
            ({}, "MY_PROJECT_VAULT is not set"),
            ({"MY_PROJECT_VAULT": str(self.base / "nope")}, "is not a folder on this machine"),
        ):
            with self.subTest(env=env):
                code, lines, err = self.cli(env=env)
                self.assertEqual(code, 3)
                self.assertEqual(lines, [])
                self.assertIn(expected, err)
                self.assertIn("vault named 'my-project'", err)
                self.assertIn('.claude/settings.local.json as "MY_PROJECT_VAULT"', err)
                self.assertIn("axiom-design:vault-init", err)

    def test_a_path_in_project_json_is_a_config_error(self):
        for entry in ({"oneDrive": "Team/my_vault"}, {"name": "x", "path": "C:/v"}, {"setting": "not a name"}):
            with self.subTest(vault=entry):
                self.link_repo(entry)
                code, _, err = self.cli(env={"DESIGN_DOCS_VAULT": str(self.vault)})
                self.assertEqual(code, 2)
                self.assertIn("project.json", err)

    def test_checking_a_folder_before_saving_it(self):
        self.link_repo({"name": "my-project"})
        code, lines, _ = self.cli("--vault", str(self.vault))
        self.assertEqual(code, 0)
        self.assertEqual(lines[2:], ["source: --vault", "setting: DESIGN_DOCS_VAULT"])
        other = self.make_vault("other_vault", "other-project")
        self.assertEqual(self.cli("--vault", str(other))[0], 4)
        plain = self.base / "plain"
        plain.mkdir()
        code, _, err = self.cli("--vault", str(plain))
        self.assertEqual(code, 3)
        self.assertIn("is not a design vault", err)


if __name__ == "__main__":
    unittest.main()
