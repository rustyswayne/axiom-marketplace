# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Tests for the UX flow scripts in axiom-design: trace_check.py in both layouts, and
ux_flow_note.py, which renders the templates for a schema v2 vault (stdlib only).

    uv run scripts/test_ux_flow.py
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN = REPO_ROOT / "plugins" / "axiom-design"
sys.path.insert(0, str(PLUGIN / "scripts"))

import trace_check  # noqa: E402
import ux_flow_note  # noqa: E402
import vault  # noqa: E402

TEMPLATES = PLUGIN / "skills" / "ux-flow" / "assets" / "templates"
EVALS = PLUGIN / "evals"
KINDS = ["hub", "1", "2", "3", "4", "5", "6"]
SLUG = "supply-overview"
# Nothing of the legacy layout may survive in a note rendered for a v2 vault.
LEGACY_LEFTOVERS = re.compile(
    r"YYYY|\*\*Status:\*\*|\*\*Date:\*\*|\*\*Project:\*\*|status/|type/|Status History|UX Flow|UX Principles|_ux/"
    r"|\{slug\}|\{project\}|umbrella|related_design|\*\*Primary role:\*\*"
)


def quiet(func, *args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = func(*args)
    return code, out.getvalue(), err.getvalue()


GOLDEN = REPO_ROOT / "scripts" / "golden"
LEGACY_FIXTURES = {
    "review-before-approving": EVALS / "ux-flow-trace-check" / "review-before-approving" / "files" / "2026-11-04-supply-overview",
    "gate-blocks-unapproved-stage": EVALS / "ux-flow" / "gate-blocks-unapproved-stage" / "files" / "vault" / "UX" / "2026-11-04-supply-overview",
}


class LegacyLayoutIsUnchanged(unittest.TestCase):
    """The results on the two legacy fixtures, recorded before v2 support was added."""

    def test_the_json_output_matches_what_main_gave_before_v2_support(self):
        # scripts/golden/ holds the --json output of origin/main's trace_check.py on these folders.
        for name, folder in LEGACY_FIXTURES.items():
            with self.subTest(fixture=name):
                code, out, _ = quiet(trace_check.main, [str(folder), "--json"])
                golden = (GOLDEN / f"trace_check_{name}.json").read_text(encoding="utf-8")
                self.assertEqual(json.loads(out), json.loads(golden))
                self.assertEqual(out.strip().splitlines(), golden.strip().splitlines())

    def counts(self, folder: Path) -> tuple[int, int]:
        report = trace_check.check(folder)
        self.assertNotIn("layout", report.summary)
        return len(report.errors), len(report.warnings)

    def test_the_review_fixture_still_has_11_errors_and_18_warnings(self):
        folder = EVALS / "ux-flow-trace-check" / "review-before-approving" / "files" / "2026-11-04-supply-overview"
        self.assertEqual(self.counts(folder), (11, 18))

    def test_the_gate_fixture_still_has_0_errors_and_9_warnings(self):
        folder = EVALS / "ux-flow" / "gate-blocks-unapproved-stage" / "files" / "vault" / "UX" / "2026-11-04-supply-overview"
        self.assertEqual(self.counts(folder), (0, 9))

    def test_a_ux_folder_inside_a_v2_vault_is_still_the_legacy_layout(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            (root / "_meta").mkdir()
            (root / "_meta" / "vault.json").write_text("{}", encoding="utf-8")
            self.assertIsNone(trace_check.v2_vault_root(root / "UX" / "2026-11-04-x"))
            self.assertEqual(trace_check.v2_vault_root(root / "50-designs" / "x"), root)
            self.assertIsNone(trace_check.v2_vault_root(Path(d).resolve().parent / "50-designs" / "x"))


class V2Vault(unittest.TestCase):
    """A fresh v2 vault with one rendered UX flow (the hub and all six stage notes)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "v"
        code, _, err = quiet(vault.main, [str(self.root), "init", "--areas", "supply"])
        self.assertEqual(code, 0, err)
        self.folder = self.root / "50-designs" / SLUG

    def note(self, kind: str, *extra: str) -> tuple[int, str, str]:
        argv = [kind, "--vault", str(self.root), "--slug", SLUG, "--title", "Supply overview", "--area", "supply"]
        return quiet(ux_flow_note.main, argv + ["--date", "2026-12-02", *extra])

    def accept(self, number: int, approver: str = "Dana") -> None:
        self.edit(self.stage(number), "status: draft", "status: accepted")
        self.edit(self.stage(number), 'approved_by: ""', f'approved_by: "{approver}"')

    def render_all(self, keep_accepted: bool = False) -> None:
        """Render the hub and all six stages. A stage is only created once the one before it is accepted."""
        for kind in KINDS:
            if kind not in ("hub", "1"):
                self.accept(int(kind) - 1)
            code, _, err = self.note(kind)
            self.assertEqual(code, 0, err)
        if keep_accepted:
            return
        for number in range(1, 6):  # back to the raw template state: draft, nobody approved
            self.edit(self.stage(number), "status: accepted", "status: draft")
            self.edit(self.stage(number), 'approved_by: "Dana"', 'approved_by: ""')

    def stage(self, number: int) -> Path:
        return self.folder / f"{SLUG}.ux-{number}-{trace_check.STAGES[number]}.md"

    def edit(self, path: Path, old: str, new: str) -> None:
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def findings(self) -> tuple[str, str]:
        report = trace_check.check(self.folder)
        return "\n".join(report.errors), "\n".join(report.warnings)


class Render(V2Vault):
    def test_all_seven_notes_render_with_nothing_of_the_legacy_layout_left(self):
        self.render_all()
        names = sorted(p.name for p in self.folder.glob("*.md"))
        self.assertEqual(
            names,
            sorted(
                [f"{SLUG}.md", f"{SLUG}.log.md", f"{SLUG}.ux.md"]
                + [f"{SLUG}.ux-{n}-{name}.md" for n, name in trace_check.STAGES.items()]
            ),
        )
        for path in self.folder.glob(f"{SLUG}.ux*.md"):
            with self.subTest(note=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertIsNone(LEGACY_LEFTOVERS.search(text), LEGACY_LEFTOVERS.search(text))
                self.assertIn("type: part", text)
                self.assertIn(f'parent: "[[{SLUG}]]"', text)
                self.assertIn("status: draft", text)

    def test_the_rendered_flow_lints_clean(self):
        self.render_all()
        code, out, _ = quiet(vault.main, [str(self.root), "lint"])
        self.assertEqual(code, 0, out)
        self.assertRegex(out.strip().splitlines()[-1], r"0 errors, 0 warnings$")

    def test_every_section_and_placeholder_of_the_template_is_kept(self):
        self.render_all()
        for number, name in trace_check.STAGES.items():
            with self.subTest(stage=number):
                template = (TEMPLATES / f"ux-flow-{number}-{name}-template.md").read_text(encoding="utf-8")
                rendered = self.stage(number).read_text(encoding="utf-8")
                wanted = [h for h in re.findall(r"^#{2,3} .+$", template, re.M) if h != "## Status History"]
                wanted = ["## TL;DR" if h == "## Review this" else h for h in wanted]
                self.assertEqual(re.findall(r"^#{2,3} .+$", rendered, re.M), wanted)
        self.assertIn("| C1 |", self.stage(3).read_text(encoding="utf-8"))
        self.assertIn(f"[[{SLUG}.ux-2-tasks#T1\\|T1]]", self.stage(3).read_text(encoding="utf-8"))

    def test_the_hub_points_at_the_view_and_lists_unstarted_stages_as_code(self):
        self.note("hub")
        hub = (self.folder / f"{SLUG}.ux.md").read_text(encoding="utf-8")
        self.assertIn("![[90-views/ux-flow.base#This feature]]", hub)
        self.assertIn(f"| 3 | Content inventory | `{SLUG}.ux-3-content` |", hub)
        self.assertIn("current_stage: 1", hub)

    def test_a_missing_design_gets_a_stub_and_an_existing_one_is_left_alone(self):
        code, out, _ = self.note("hub")
        self.assertEqual(code, 0)
        self.assertIn(f"wrote 50-designs/{SLUG}/{SLUG}.md", out)
        stub = (self.folder / f"{SLUG}.md").read_text(encoding="utf-8")
        self.assertIn("type: design", stub)
        self.assertIn(f"[[{SLUG}.ux]]", stub)

        other = self.root / "50-designs" / "bed-board"
        other.mkdir()
        (other / "bed-board.md").write_text("mine\n", encoding="utf-8")
        argv = ["hub", "--vault", str(self.root), "--slug", "bed-board", "--title", "Bed board"]
        code, out, _ = quiet(ux_flow_note.main, argv)
        self.assertEqual(code, 0)
        self.assertEqual((other / "bed-board.md").read_text(encoding="utf-8"), "mine\n")
        self.assertIn("add a Parts row for [[bed-board.ux]]", out)

    def test_it_never_overwrites_and_keeps_the_stage_order(self):
        code, _, err = self.note("1")
        self.assertEqual(code, 2)
        self.assertIn("run this script with 'hub' first", err)
        self.note("hub")
        code, _, err = self.note("2")
        self.assertEqual(code, 2)
        self.assertIn("stage 1 has no note yet", err)
        self.assertEqual(self.note("1")[0], 0)
        before = self.stage(1).read_bytes()
        code, _, err = self.note("1")
        self.assertEqual(code, 2)
        self.assertIn("already exists", err)
        self.assertEqual(self.stage(1).read_bytes(), before)

    def test_a_stage_is_created_only_after_the_one_before_it_is_accepted(self):
        self.note("hub")
        self.note("1")
        for status in ("draft", "proposed", "parked"):
            with self.subTest(status=status):
                text = self.stage(1).read_text(encoding="utf-8")
                self.stage(1).write_text(re.sub(r"^status: \w+", f"status: {status}", text, flags=re.M), encoding="utf-8")
                code, _, err = self.note("2")
                self.assertEqual(code, 2)
                self.assertIn(f"stage 1 is {status}; a stage starts after a person accepts the one before it", err)
                self.assertFalse(self.stage(2).exists())
        text = self.stage(1).read_text(encoding="utf-8")
        self.stage(1).write_text(re.sub(r"^status: \w+", "status: done", text, flags=re.M), encoding="utf-8")
        self.assertEqual(self.note("2")[0], 0)

    def test_the_area_must_be_one_the_vault_lists(self):
        argv = ["hub", "--vault", str(self.root), "--slug", SLUG, "--title", "T", "--area", "nope"]
        code, _, err = quiet(ux_flow_note.main, argv)
        self.assertEqual(code, 2)
        self.assertIn("'nope' is not an area of this vault; its _meta/vault.json lists: supply", err)
        self.assertFalse(self.folder.exists())

    def test_the_primary_role_lives_in_the_property_only(self):
        self.render_all()
        for path in self.folder.glob(f"{SLUG}.ux*.md"):
            with self.subTest(note=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("**Primary role:**", text)
        self.assertIn('primary_role: ""', (self.folder / f"{SLUG}.ux.md").read_text(encoding="utf-8"))

    def test_bad_slugs_and_legacy_vaults_are_refused(self):
        for slug in ("2026-12-02-supply", "Supply Overview", "supply_overview"):
            with self.subTest(slug=slug):
                argv = ["hub", "--vault", str(self.root), "--slug", slug, "--title", "T"]
                code, _, err = quiet(ux_flow_note.main, argv)
                self.assertEqual(code, 2)
                self.assertIn("is not a slug", err)
        plain = self.root.parent / "plain"
        plain.mkdir()
        code, _, err = quiet(ux_flow_note.main, ["hub", "--vault", str(plain), "--slug", "x", "--title", "T"])
        self.assertEqual(code, 2)
        self.assertIn("not a schema v2 vault", err)

    def test_a_title_with_a_colon_or_a_quote_still_gives_valid_properties(self):
        argv = ["hub", "--vault", str(self.root), "--slug", SLUG, "--title", 'Beds: the "live" board']
        self.assertEqual(quiet(ux_flow_note.main, argv)[0], 0)
        code, out, _ = quiet(vault.main, [str(self.root), "lint"])
        self.assertEqual(code, 0, out)


class SameTraceInBothLayouts(V2Vault):
    def test_the_raw_templates_give_the_same_findings_in_both_layouts(self):
        self.render_all()
        v2 = trace_check.check(self.folder)

        legacy = self.root.parent / "ux-flow" / f"2026-12-02-{SLUG}"
        legacy.mkdir(parents=True)
        for kind in KINDS:
            source = "ux-flow-hub-template.md" if kind == "hub" else f"ux-flow-{kind}-{trace_check.STAGES[int(kind)]}-template.md"
            suffix = "" if kind == "hub" else f"-{kind}-{trace_check.STAGES[int(kind)]}"
            text = (TEMPLATES / source).read_text(encoding="utf-8").replace("YYYY-MM-DD-{slug}", f"2026-12-02-{SLUG}")
            (legacy / f"2026-12-02-{SLUG}{suffix}.md").write_text(text, encoding="utf-8")
        v1 = trace_check.check(legacy)

        def normalized(lines: list[str]) -> list[str]:
            return sorted(line.lower() for line in lines)

        self.assertEqual(normalized(v2.errors), normalized(v1.errors))
        self.assertEqual(normalized(v2.warnings), normalized(v1.warnings))
        self.assertEqual(v2.summary["layout"], "v2")
        for key in ("roles", "tasks", "content", "groups", "secondary_views", "brief_elements"):
            self.assertEqual(v2.summary[key], v1.summary[key], key)


class V2Findings(V2Vault):
    def setUp(self):
        super().setUp()
        self.render_all()

    def test_the_design_hub_the_log_and_other_parts_are_not_stages(self):
        (self.folder / f"{SLUG}.api.md").write_text(
            f'---\ntype: part\nstatus: draft\nsummary: An API part.\nparent: "[[{SLUG}]]"\nstage: 2\n---\n\n# API\n',
            encoding="utf-8",
        )
        errors, warnings = self.findings()
        self.assertNotIn("two notes claim stage", errors)
        self.assertIn(f"{SLUG}.api.md has stage: 2 but is not named {SLUG}.ux-2-tasks.md", warnings)
        self.assertNotIn("no UX hub", warnings)

    def test_a_stage_note_copied_from_a_template_is_still_traced_and_is_an_error(self):
        # The legacy templates have no "type" property. A copy must not vanish from the trace.
        before = trace_check.check(self.folder)
        self.edit(self.stage(3), "type: part\n", "")
        after = trace_check.check(self.folder)
        errors = "\n".join(after.errors)
        self.assertIn(f"[stage 3] {SLUG}.ux-3-content.md has no 'type: part': a stage note copied from a template", errors)
        self.assertEqual(after.summary["stages"].keys(), before.summary["stages"].keys())
        self.assertEqual(len(after.errors), len(before.errors) + 1)
        self.assertNotIn("stage 4 exists but stage 3 doesn't", errors)

    def test_a_note_that_is_almost_a_stage_note_is_reported(self):
        hub = self.folder / f"{SLUG}.ux.md"
        self.edit(hub, "type: part\n", "")
        (self.folder / "other-thing.ux-1-roles.md").write_text(
            f'---\ntype: part\nstatus: draft\nsummary: x\nparent: "[[{SLUG}]]"\nstage: 6\n---\n\n# x\n', encoding="utf-8"
        )
        (self.folder / f"{SLUG}.ux-9-extra.md").write_text("---\ntype: part\n---\n", encoding="utf-8")
        (self.folder / f"{SLUG}.ux-2-flows.md").write_text("---\ntype: part\n---\n\nNo stage property.\n", encoding="utf-8")
        errors, warnings = self.findings()
        self.assertIn(f"{SLUG}.ux.md is the UX hub but has no 'type: part'", warnings)
        self.assertIn(f"other-thing.ux-1-roles.md has stage: 6 but is not named {SLUG}.ux-6-brief.md; not checked", warnings)
        self.assertIn(f"{SLUG}.ux-2-flows.md is named like a stage note but has no 'stage: 1-6' property", warnings)
        self.assertNotIn("two notes claim stage", errors)
        self.assertNotIn("no UX hub", warnings)

    def test_status_belongs_in_the_lowercase_property_only(self):
        one = self.stage(1)
        self.edit(one, "status: draft", "status: Accepted")
        self.edit(one, "tags: [area/supply]", "tags: [area/supply, status/accepted]")
        self.edit(one, "**Authors:** [names]", "**Status:** Accepted  \n**Authors:** [names]")
        with one.open("a", encoding="utf-8") as handle:
            handle.write("\n## Status History\n\n| Date | Status |\n|---|---|\n| 2026-12-02 | Draft |\n")
        errors, warnings = self.findings()
        self.assertIn("[stage 1] status 'Accepted' is not one of", errors)
        self.assertIn("[stage 1] status tag 'status/accepted' found", errors)
        self.assertIn("[stage 1] '**Status:**' line found", errors)
        self.assertIn("[stage 1] '## Status History' section found", warnings)

    def test_accepted_or_done_opens_the_gate_and_needs_an_approver(self):
        self.edit(self.stage(1), "status: draft", "status: done")
        errors, _ = self.findings()
        self.assertIn("[stage 1] done with no approved_by", errors)
        self.assertNotIn("stage 1 is done", errors)
        self.assertIn("[stage 3] started before its gate: stage 2 is draft, not accepted", errors)
        self.edit(self.stage(1), 'approved_by: ""', 'approved_by: "Dana"')
        self.assertNotIn("with no approved_by", self.findings()[0])

    def test_a_link_to_a_log_row_is_not_a_role(self):
        self.edit(self.stage(1), "## Interview", f"See [[{SLUG}.log#R07|R07]].\n\n## Interview")
        self.assertNotIn("R07", self.findings()[0])

    def test_principles_are_cited_by_name_and_their_status_counts(self):
        for name, status in (("show-less-first", "accepted"), ("act-first", "proposed"), ("old-rule", "dropped")):
            (self.root / "40-principles" / f"{name}.md").write_text(
                f"---\ntype: principle\ndomain: ux\nstatus: {status}\nsummary: A principle.\n---\n\n# {name}\n",
                encoding="utf-8",
            )
        self.edit(
            self.stage(3),
            "## Inventory",
            "Cuts rest on [[show-less-first]], [[act-first]], [[old-rule]], and [[UX Principles#P1|P1]].\n\n## Inventory",
        )
        errors, warnings = self.findings()
        self.assertIn("[stage 3] cites the principle [[old-rule]], which is dropped", errors)
        self.assertIn("[stage 3] cites P1 by number; in a v2 vault cite the principle note by name", errors)
        self.assertIn("[stage 3] cites the principle [[act-first]], which is proposed", warnings)
        self.assertNotIn("cites the principle [[show-less-first]]", errors + warnings)
        summary = trace_check.check(self.folder).summary
        self.assertEqual(
            summary["principles_cited"], {"act-first": "candidate", "old-rule": "retired", "show-less-first": "adopted"}
        )

    def test_placeholders_and_dated_names_in_links_are_flagged(self):
        self.edit(self.stage(1), "## Interview", "[[principle-name]] and [[2026-11-04-supply-overview-1-roles]].\n\n## Interview")
        _, warnings = self.findings()
        self.assertIn("template placeholder link left in: [[principle-name]]", warnings)
        self.assertIn("dated note name in a link: [[2026-11-04-supply-overview-1-roles]]", warnings)

    def test_a_past_draft_stage_needs_its_review_block_filled_in_under_tldr(self):
        self.edit(self.stage(1), "status: draft", "status: proposed")
        self.assertNotIn("review block", self.findings()[1])  # the TL;DR section holds it
        self.edit(self.stage(1), "## TL;DR", "## Notes")
        self.assertIn("[stage 1] no filled-in '## TL;DR' review block", self.findings()[1])

    def test_the_report_names_the_layout(self):
        code, out, _ = quiet(trace_check.main, [str(self.folder)])
        self.assertEqual(code, 1)
        self.assertIn("Layout: schema v2 design folder", out)


class StatusesComeFromTheSchema(unittest.TestCase):
    """Neither script keeps its own copy of the status list: both read ``_meta/schema.json`` through vault.py."""

    def test_both_scripts_hold_the_lists_the_schema_file_gives(self):
        self.assertEqual(trace_check.V2_STATUSES, set(vault.TYPE_STATUSES["design"]))  # stage notes are design parts
        self.assertEqual(trace_check.V2_GATE_OPEN, vault.GATE_OPEN)
        self.assertEqual(trace_check.V2_RETIRED, vault.INACTIVE)
        self.assertEqual(ux_flow_note.GATE_OPEN, vault.GATE_OPEN)

    def test_neither_source_lists_the_statuses(self):
        for name in ("trace_check.py", "ux_flow_note.py"):
            source = (PLUGIN / "scripts" / name).read_text(encoding="utf-8")
            # "superseded" stays in trace_check.py: it is also a status word of the legacy layout.
            for status in ("parked", "dropped", "done"):
                self.assertNotIn(f'"{status}"', source, f"{name} lists {status}")


if __name__ == "__main__":
    unittest.main()
