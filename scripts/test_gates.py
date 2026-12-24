# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Tests for the PR gate scripts (stdlib only).

    uv run scripts/test_gates.py
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plugins" / "axiom-design" / "scripts"))

import check_md_format as mdformat  # noqa: E402
import check_plugin_versions as versions  # noqa: E402
import check_skill_refs as refs  # noqa: E402

CHANGELOG = """# Changelog

## axiom-design

### 1.0.2 — 2026-11-12

- fix

### 1.0.1 — 2026-11-12

- fix

## axiom-repos

### 1.0.0

- first
"""


class PluginVersions(unittest.TestCase):
    def test_semver(self):
        self.assertEqual(versions.parse_semver("1.10.2"), (1, 10, 2))
        for bad in ("1.0", "v1.0.0", "1.0.0-beta", "", None, 3):
            self.assertIsNone(versions.parse_semver(bad))

    def test_changed_plugins(self):
        paths = ["plugins/a/skills/x/SKILL.md", "plugins\\b\\scripts\\s.py", "CHANGELOG.md", "plugins/README.md", "scripts/x.py"]
        self.assertEqual(versions.changed_plugins(paths), {"a", "b"})

    def test_changelog_has(self):
        self.assertTrue(versions.changelog_has(CHANGELOG, "axiom-design", "1.0.2"))
        self.assertTrue(versions.changelog_has(CHANGELOG, "axiom-repos", "1.0.0"))
        # The entry must sit under the plugin's own heading, and match the whole version.
        self.assertFalse(versions.changelog_has(CHANGELOG, "axiom-repos", "1.0.2"))
        self.assertFalse(versions.changelog_has(CHANGELOG, "axiom-design", "1.0"))
        self.assertFalse(versions.changelog_has(CHANGELOG, "axiom-design", "1.0.20"))

    def test_bump_passes(self):
        out = versions.problems({"axiom-design"}, {"axiom-design": "1.0.1"}, {"axiom-design": "1.0.2"}, CHANGELOG)
        self.assertEqual(out, [])

    def test_no_bump_fails(self):
        out = versions.problems({"axiom-design"}, {"axiom-design": "1.0.2"}, {"axiom-design": "1.0.2"}, CHANGELOG)
        self.assertEqual(len(out), 1)
        self.assertIn("not higher", out[0])

    def test_lower_version_fails(self):
        out = versions.problems({"axiom-design"}, {"axiom-design": "1.0.2"}, {"axiom-design": "1.0.1"}, CHANGELOG)
        self.assertIn("not higher", out[0])

    def test_numeric_not_string_order(self):
        out = versions.problems({"p"}, {"p": "1.9.0"}, {"p": "1.10.0"}, "## p\n\n### 1.10.0\n")
        self.assertEqual(out, [])

    def test_bump_without_changelog_fails(self):
        out = versions.problems({"axiom-repos"}, {"axiom-repos": "0.9.0"}, {"axiom-repos": "1.0.1"}, CHANGELOG)
        self.assertEqual(len(out), 1)
        self.assertIn("CHANGELOG.md", out[0])

    def test_new_plugin_needs_version_and_changelog(self):
        self.assertEqual(versions.problems({"axiom-repos"}, {}, {"axiom-repos": "1.0.0"}, CHANGELOG), [])
        self.assertIn("missing", versions.problems({"x"}, {}, {"x": None}, CHANGELOG)[0])
        self.assertIn("CHANGELOG.md", versions.problems({"x"}, {}, {"x": "1.0.0"}, CHANGELOG)[0])

    def test_removed_plugin_is_ignored(self):
        self.assertEqual(versions.problems({"gone"}, {"gone": "1.0.0"}, {}, CHANGELOG), [])

    def test_unchanged_plugin_is_ignored(self):
        self.assertEqual(versions.problems(set(), {"a": "1.0.0"}, {"a": "1.0.0"}, CHANGELOG), [])

    def test_split_z_keeps_non_ascii_paths_whole(self):
        out = versions.split_z("plugins/p/notes-café.md\0scripts/x.py\0")
        self.assertEqual(out, ["plugins/p/notes-café.md", "scripts/x.py"])
        self.assertEqual(versions.changed_plugins(out), {"p"})
        self.assertEqual(versions.split_z(""), [])

    def test_unparseable_base_version_is_not_a_gap(self):
        # The head version is valid, so it differs from the base: the version did change.
        log = "## p\n\n### 1.0.0\n"
        self.assertEqual(versions.problems({"p"}, {"p": "1.0"}, {"p": "1.0.0"}, log), [])
        self.assertEqual(versions.problems({"p"}, {"p": None}, {"p": "1.0.0"}, log), [])
        # An invalid head version is always an error.
        out = versions.problems({"p"}, {"p": "1.0.0"}, {"p": "1.0"}, "## p\n\n### 1.0\n")
        self.assertIn("not major", out[0])

    def test_marketplace_version_flagged(self):
        out = versions.marketplace_problems({"plugins": [{"name": "a"}, {"name": "b", "version": "1.0.0"}]})
        self.assertEqual(len(out), 1)
        self.assertIn("'b'", out[0])


SKILLS = {"design-docs": {"axiom-design"}, "ux-flow": {"axiom-design"}}


class CrossRefs(unittest.TestCase):
    def check(self, text, own=None):
        return [line for line, _ in refs.cross_ref_problems(text, SKILLS, own)]

    def test_bare_code_span_flagged(self):
        self.assertEqual(self.check("x\nuse `design-docs` here\n"), [2])

    def test_namespaced_ok(self):
        self.assertEqual(self.check("use `axiom-design:design-docs` here"), [])
        self.assertEqual(self.check("run /axiom-design:ux-flow now"), [])

    def test_slash_command_flagged(self):
        self.assertEqual(self.check("run /ux-flow now"), [1])

    def test_own_skill_exempt(self):
        self.assertEqual(self.check("the `ux-flow` process", own="ux-flow"), [])
        self.assertEqual(self.check("the `design-docs` skill", own="ux-flow"), [1])

    def test_fenced_block_skipped(self):
        self.assertEqual(self.check("```\n`design-docs`\n```\n"), [])

    def test_nested_fence_is_content(self):
        text = "````markdown\n```text\n`design-docs`\n```\n`design-docs`\n````\n`design-docs`\n"
        self.assertEqual(self.check(text), [7])

    def test_paths_and_prose_not_flagged(self):
        text = "the `.design-docs/` vault, the `ux-flow/` folder, and design-docs in prose"
        self.assertEqual(self.check(text), [])

    def test_same_name_in_two_plugins_names_both(self):
        skills = {"review": {"axiom-repos", "axiom-engineering"}}
        out = refs.cross_ref_problems("use `review`", skills, None)
        self.assertIn("'axiom-engineering:review' or 'axiom-repos:review'", out[0][1])

    def test_repo_skill_path(self):
        self.assertEqual(self.check("see `.claude/skills/x/SKILL.md`"), [1])
        self.assertEqual(self.check("put it in `~/.claude/skills/` instead"), [])


class LinkTargets(unittest.TestCase):
    def test_parentheses_in_target(self):
        self.assertEqual(refs.link_targets("[a](foo(1).md)"), ["foo(1).md"])
        self.assertEqual(refs.link_targets("see [a](foo(1).md) and [b](x.md)"), ["foo(1).md", "x.md"])

    def test_angle_brackets_allow_spaces(self):
        self.assertEqual(refs.link_targets("[a](<my notes.md>)"), ["my notes.md"])

    def test_title_is_dropped(self):
        self.assertEqual(refs.link_targets("[a](x.md \"A title\") [b](y.md 't')"), ["x.md", "y.md"])

    def test_not_a_link(self):
        for text in ("[a](two words)", "[a](<unclosed.md)", "[a](", "no link here"):
            self.assertEqual(refs.link_targets(text), [], text)

    def test_dangling_angle_link_is_checked(self):
        out = refs.link_problems(
            "[a](<my notes.md>)", Path("/repo/plugins/p/skills/s/SKILL.md"), Path("/repo/plugins/p"), lambda p: False
        )
        self.assertIn("my notes.md", out[0][1])


class Links(unittest.TestCase):
    ROOT = Path("/repo/plugins/p")
    FILE = ROOT / "skills" / "s" / "SKILL.md"

    def check(self, text, existing=(), root=ROOT):
        have = {Path(e) for e in existing}
        return [m for _, m in refs.link_problems(text, self.FILE, root, lambda p: p in have)]

    def test_existing_link_ok(self):
        self.assertEqual(self.check("[a](references/x.md)", ["/repo/plugins/p/skills/s/references/x.md"]), [])

    def test_missing_link_flagged(self):
        self.assertIn("does not exist", self.check("[a](references/x.md)")[0])

    def test_anchor_and_title(self):
        self.assertEqual(self.check('[a](references/x.md#top "T")', ["/repo/plugins/p/skills/s/references/x.md"]), [])

    def test_skipped_targets(self):
        for t in ("https://x.y/z", "mailto:a@b.c", "#section", "/abs/path"):
            self.assertEqual(self.check(f"[a]({t})"), [])

    def test_leaving_plugin_flagged(self):
        out = self.check("[a](../../../../scripts/x.py)", ["/repo/scripts/x.py"])
        self.assertIn("leaves the plugin", out[0])

    def test_dotdot_inside_plugin_ok(self):
        self.assertEqual(self.check("[a](../../scripts/x.py)", ["/repo/plugins/p/scripts/x.py"]), [])

    def test_code_and_fence_skipped(self):
        self.assertEqual(self.check("`[a](nope.md)`\n```\n[a](nope.md)\n```\n"), [])

    def test_root_doc_has_no_plugin_limit(self):
        file = Path("/repo/README.md")
        out = refs.link_problems("[a](plugins/p/x.md)", file, None, lambda p: p == Path("/repo/plugins/p/x.md"))
        self.assertEqual(out, [])


class Fences(unittest.TestCase):
    def test_unclosed_fence_reported(self):
        # Opened with four backticks, "closed" with three: still open at the end.
        lines = "text\n````markdown\nbody\n```\nmore\n".split("\n")
        self.assertEqual(mdformat.unclosed_fence_line(lines), 1)

    def test_closed_and_nested_fences_pass(self):
        ok = "a\n````markdown\n```text\nx\n```\n````\nb\n```\ny\n```\n".split("\n")
        self.assertIsNone(mdformat.unclosed_fence_line(ok))

    def test_quoted_fence_is_tracked(self):
        self.assertEqual(mdformat.unclosed_fence_line("> ```text\n> x\n".split("\n")), 0)

    def test_check_reports_unclosed_fence(self):
        with tempfile.TemporaryDirectory() as d:
            note = Path(d) / "n.md"
            note.write_text("# T\n\n````markdown\n```\nbody\n", encoding="utf-8")
            findings = mdformat.check(note)
        self.assertEqual(len(findings), 1)
        self.assertIn("never closed", findings[0])

    def test_skill_refs_uses_the_formatters_fence_rule(self):
        self.assertIs(refs.advance_fence, mdformat.advance_fence)


class Tables(unittest.TestCase):
    def test_a_table_right_under_text_is_reported(self):
        lines = "Intro line:\n| A | B |\n|---|---|\n| 1 | 2 |\n".split("\n")
        self.assertEqual(mdformat.table_start_indexes(lines), [1])

    def test_a_table_after_an_empty_line_passes(self):
        lines = "Intro line:\n\n| A | B |\n|---|---|\n| 1 | 2 |\n".split("\n")
        self.assertEqual(mdformat.table_start_indexes(lines), [])

    def test_a_table_in_a_fence_or_a_quote_is_skipped(self):
        lines = "text\n```\ntext\n| A |\n```\n> text\n> | A |\n".split("\n")
        self.assertEqual(mdformat.table_start_indexes(lines), [])

    def test_check_reports_the_table(self):
        with tempfile.TemporaryDirectory() as d:
            note = Path(d) / "n.md"
            note.write_text("# T\n\nSee below.\n| A |\n|---|\n| 1 |\n", encoding="utf-8")
            findings = mdformat.check(note)
        self.assertEqual(len(findings), 1)
        self.assertIn("no empty line above", findings[0])


class BundledScripts(unittest.TestCase):
    """CLAUDE.md rule 8: a plugin's scripts use the standard library only, and no private index."""

    def test_no_plugin_script_declares_a_dependency_or_an_index(self):
        plugins = Path(__file__).resolve().parent.parent / "plugins"
        scripts = [p for p in plugins.rglob("*.py") if "__pycache__" not in p.parts and "evals" not in p.parts]
        self.assertTrue(scripts)
        for script in scripts:
            head = script.read_text(encoding="utf-8").split('"""', 1)[0]
            header = [line for line in head.splitlines() if line.startswith("#")]
            with self.subTest(script=script.relative_to(plugins).as_posix()):
                for line in header:
                    if line.startswith("# dependencies"):
                        self.assertEqual(line.replace(" ", ""), "#dependencies=[]")
                    self.assertNotIn("tool.uv", line)
                    self.assertNotIn("index", line)


if __name__ == "__main__":
    unittest.main(verbosity=1)
