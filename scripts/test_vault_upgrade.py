# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Tests for vault_upgrade.py in axiom-design: a legacy vault copied into a v2 vault (stdlib only).

    uv run scripts/test_vault_upgrade.py
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN = REPO_ROOT / "plugins" / "axiom-design"
sys.path.insert(0, str(PLUGIN / "scripts"))

import trace_check  # noqa: E402
import vault  # noqa: E402
import vault_upgrade  # noqa: E402

UX_FIXTURE = PLUGIN / "evals" / "ux-flow" / "gate-blocks-unapproved-stage" / "files" / "vault" / "UX" / "2026-11-04-supply-overview"

DESIGN = """---
tags:
  - status/accepted
  - type/design
  - example
milestone: "M2"
discussions: "[[_discussions/2026-10-01-export-design]]"
snippets: "[[_snippets/2026-10-01-export-design]]"
---

# Export design

**Status:** Accepted
**Date:** 2026-10-01
**Authors:** Dana Whitfield
**Project:** [[my-project]]

---

## Context

Finance rekeys occupancy by hand. See [[ADR-0001-use-queue]] and the older [[2026-09-01-old-thing]].

## Proposed Design

A nightly job. [[_discussions/2026-10-01-export-design#D1|D1]] [[_snippets/2026-10-01-export-design#S1|[S1]]]

Details are in [[2026-10-05-export-design-retries]]. See also [[Missing Note]].

```
[[2026-09-01-old-thing]] in a code block is an example, not a link
```

## Implementation Plan

1. **Phase 1:** the query (~2 days)
2. **Phase 2:** the schedule

## Open Questions

- None.

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| 2026-10-01 | Draft | First version |
| 2026-10-03 | Accepted | Approved; see [[ADR-0001-use-queue]] and [[2026-09-01-old-thing]] |
"""

PART = """---
tags: [status/draft, type/design]
umbrella: "[[2026-10-01-export-design]]"
---

# Export design: retries

**Status:** In Review
**Date:** 2026-10-05

## Context

Three retries, then an alert. Parent: [[2026-10-01-export-design]].
"""

ARCHIVED = """---
tags: [status/implemented, type/design]
---

# Old thing

**Status:** Implemented
**Date:** 2026-09-01

## Context

Done long ago.
"""

DISCUSSION = """---
related_design: "[[../2026-10-01-export-design]]"
---

# Discussion Log: Export design

## D1

**Topic:** retries

**Revision:** Three retries. See [[2026-10-01-export-design]].
"""

SNIPPETS = """---
tags: [status/active, type/code-snippets]
related_design: "[[../2026-10-01-export-design]]"
---

# Code Snippets: Export design

## S1

**Topic:** the query
"""

ADR1 = """---
tags: [status/accepted, type/adr]
---

# ADR-0001: Use the queue

**Date:** 2026-09-20
**Status:** Accepted
**Project:** [[my-project]]

## Decision

Exports go through the queue.
"""

ADR2 = """---
tags: [status/superseded, type/adr]
---

# ADR-0002: Direct writes

**Date:** 2026-09-10
**Status:** Superseded by ADR-0001

## Decision

Write straight to finance's database.
"""

PRINCIPLES = """---
tags: [status/accepted, type/ux-principles]
status: Accepted
---

# UX principles: bed board

**Status:** Accepted

## P1

**Topic:** Act before observe
**Principle status:** Adopted
**Over:** Showing every number
**Why it matters to users:** They act on the first thing they see.
**Came from:** [[2026-10-01-export-design]] and [[Gone Note]].

## P2

**Topic:** One screen per decision
**Principle status:** Candidate
**Over:** One screen per data source

## How these were adopted

In a workshop.
"""


def tree_hash(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*")) if p.is_file()
    }


class Upgrade(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.legacy = base / "legacy"
        self.new = base / "new_vault"
        files = {
            ".obsidian/app.json": "{}",
            "Designs/2026-10-01-export-design.md": DESIGN,
            "Designs/2026-10-05-export-design-retries.md": PART,
            "Designs/_archive/2026-09-01-old-thing.md": ARCHIVED,
            "Designs/_discussions/2026-10-01-export-design.md": DISCUSSION,
            "Designs/_snippets/2026-10-01-export-design.md": SNIPPETS,
            "ADRs/ADR-0001-use-queue.md": ADR1,
            "ADRs/ADR-0002-direct-writes.md": ADR2,
            "UX/UX Principles.md": PRINCIPLES,
            "UX/UX Flow Reference.md": "# Reference\n",
            "UX/UX Flow Status.base": "filters:\n",
            "Templates/design-doc-template.md": "# [Title]\n",
            "Index/Design Status.md": "# Index\n",
            "+/an idea.md": "An idea about [[2026-10-01-export-design]].\n",
            "my-project.md": "---\ntags: [type/project]\n---\n\n# My project\n",
            "Random Notes.md": "Loose notes.\n",
        }
        for rel, text in files.items():
            path = self.legacy / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        shutil.copytree(UX_FIXTURE, self.legacy / "UX" / UX_FIXTURE.name)
        stage3 = self.legacy / "UX" / UX_FIXTURE.name / f"{UX_FIXTURE.name}-3-content.md"
        stage3.write_text(
            stage3.read_text(encoding="utf-8").replace("## Inventory", "This cut rests on [[UX Principles#P1|P1]].\n\n## Inventory", 1),
            encoding="utf-8",
        )
        hub = self.legacy / "UX" / UX_FIXTURE.name / f"{UX_FIXTURE.name}.md"
        hub.write_text(hub.read_text(encoding="utf-8").replace("| Hub created |", "| Hub created; see [[UX Principles]] |", 1), encoding="utf-8")
        self.before = tree_hash(self.legacy)

    def upgrade(self, *extra: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        argv = [str(self.legacy), "--to", str(self.new), "--date", "2026-12-02", *extra]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = vault_upgrade.main(argv)
        return code, out.getvalue(), err.getvalue()

    def read(self, rel: str) -> str:
        return (self.new / rel).read_text(encoding="utf-8")

    def props(self, rel: str) -> dict:
        return vault.parse_frontmatter(self.read(rel))[0]


class Copy(Upgrade):
    def setUp(self):
        super().setUp()
        self.code, self.out, self.err = self.upgrade()

    def test_it_runs_and_the_legacy_vault_is_untouched(self):
        self.assertEqual((self.code, self.err), (0, ""))
        self.assertEqual(tree_hash(self.legacy), self.before)

    def test_the_new_vault_lints_with_no_errors(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = vault.main([str(self.new), "lint"])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn("Lint of the new vault:", self.out)
        self.assertIn(" 0 errors,", self.out)

    def test_a_design_becomes_a_hub_with_status_in_the_property(self):
        rel = "50-designs/export-design/export-design.md"
        props = self.props(rel)
        self.assertEqual(props["type"], "design")
        self.assertEqual(props["status"], "accepted")
        self.assertEqual(props["created"], "2026-10-01")
        self.assertEqual(props["owner"], "Dana Whitfield")
        self.assertEqual(props["legacy"], "true")
        self.assertEqual(props["tags"], [])
        text = self.read(rel)
        for gone in ("**Status:**", "**Date:**", "**Project:**", "status/", "type/design", "## Status History", "## Implementation Plan", "milestone"):
            self.assertNotIn(gone, text)
        self.assertIn("## Context", text)
        self.assertIn("## Open Questions", text)

    def test_links_are_rewritten_to_the_new_names(self):
        text = self.read("50-designs/export-design/export-design.md")
        self.assertIn("See [[ADR-0001-use-queue]] and the older [[old-thing]].", text)
        self.assertIn("[[export-design.log#D1|D1]]", text)
        self.assertIn("[[export-design.snippets#S1|[S1]]]", text)
        self.assertIn("Details are in [[export-design.retries]].", text)
        self.assertIn("[[2026-09-01-old-thing]] in a code block", text)
        self.assertIn("[[export-design]]", self.read("00-inbox/an-idea.md"))
        self.assertIn("export-design.md: [[Missing Note]]", self.out)
        # Links to notes the upgrade itself creates (a plan, a log) do resolve.
        self.assertNotIn("[[export-design.plan]]", self.out.split("Links that no longer resolve")[1])
        self.assertNotIn("[[old-thing.log]]", self.out)

    def test_the_legacy_header_block_leaves_no_stray_rule(self):
        text = self.read("50-designs/export-design/export-design.md")
        self.assertIn("# Export design\n\n## Context", text)

    def test_the_plan_and_the_history_leave_the_design(self):
        plan = self.read("50-designs/export-design/export-design.plan.md")
        self.assertIn("**Phase 1:** the query", plan)
        self.assertEqual(vault.parse_frontmatter(plan)[0]["parent"], "[[export-design]]")
        hub = self.read("50-designs/export-design/export-design.md")
        self.assertIn("| [[export-design.plan]] |", hub)
        self.assertIn("| [[export-design.retries]] |", hub)
        self.assertIn("| [[export-design.snippets]] |", hub)
        log = self.read("50-designs/export-design/export-design.log.md")
        self.assertIn("| R01 | 2026-12-02 | Copied from the legacy vault", log)
        self.assertIn("| 2026-10-03 | Accepted | Approved; see", log)
        self.assertIn("## D1", log)
        self.assertIn("See [[export-design]].", log)

    def test_an_umbrella_child_becomes_a_part(self):
        props = self.props("50-designs/export-design/export-design.retries.md")
        self.assertEqual((props["type"], props["status"], props["parent"]), ("part", "proposed", "[[export-design]]"))

    def test_archived_work_keeps_its_place_by_type_and_its_status(self):
        props = self.props("50-designs/old-thing/old-thing.md")
        self.assertEqual(props["status"], "done")
        self.assertFalse((self.new / "50-designs" / "_archive").exists())
        index = io.StringIO()
        with contextlib.redirect_stdout(index):
            vault.main([str(self.new), "index", "--type", "design"])
        self.assertNotIn("old-thing", index.getvalue())

    def test_decisions_keep_their_numbers_and_supersede_by_property(self):
        new = self.props("60-decisions/ADR-0001-use-queue.md")
        old = self.props("60-decisions/ADR-0002-direct-writes.md")
        self.assertEqual((new["id"], new["status"], new["created"]), ("ADR-0001", "accepted", "2026-09-20"))
        self.assertEqual(new["supersedes"], ["[[ADR-0002-direct-writes]]"])
        self.assertEqual(old["status"], "superseded")

    def test_the_ux_flow_becomes_parts_that_pass_the_trace_check(self):
        folder = self.new / "50-designs" / "supply-overview"
        self.assertEqual(
            sorted(p.name for p in folder.glob("*.md")),
            ["supply-overview.log.md", "supply-overview.md", "supply-overview.ux-1-roles.md", "supply-overview.ux-2-tasks.md",
             "supply-overview.ux-3-content.md", "supply-overview.ux.md"],
        )
        stage = self.props("50-designs/supply-overview/supply-overview.ux-3-content.md")
        self.assertEqual((stage["type"], stage["status"], stage["stage"]), ("part", "proposed", "3"))
        self.assertEqual(stage["depends_on"], ["[[supply-overview.ux-2-tasks]]"])
        self.assertEqual(stage["implements"], ["[[act-before-observe]]"])
        self.assertIn("This cut rests on [[act-before-observe]].", self.read("50-designs/supply-overview/supply-overview.ux-3-content.md"))
        report = trace_check.check(folder)
        self.assertEqual(report.errors, [])
        self.assertEqual(report.summary["layout"], "v2")
        self.assertEqual(report.summary["principles_cited"], {"act-before-observe": "adopted"})
        self.assertEqual(self.props("50-designs/supply-overview/supply-overview.md")["type"], "design")

    def test_each_principle_becomes_its_own_note(self):
        one = self.props("40-principles/act-before-observe.md")
        two = self.props("40-principles/one-screen-per-decision.md")
        self.assertEqual((one["type"], one["domain"], one["status"]), ("principle", "ux", "accepted"))
        self.assertEqual(two["status"], "proposed")
        self.assertEqual(one["summary"], "Act before observe, over showing every number.")
        self.assertIn("How these were adopted", self.read("00-inbox/ux-principles-legacy.md"))

    def test_links_in_a_status_history_are_rewritten(self):
        log = self.read("50-designs/export-design/export-design.log.md")
        self.assertIn("Approved; see [[ADR-0001-use-queue]] and [[old-thing]] |", log)
        # A UX flow with no design note of its own: its history is rewritten too.
        ux_log = self.read("50-designs/supply-overview/supply-overview.log.md")
        self.assertIn("Hub created; see [[ux-principles-legacy]] |", ux_log)

    def test_a_principle_links_the_new_names_and_its_broken_links_are_reported(self):
        text = self.read("40-principles/act-before-observe.md")
        self.assertIn("**Came from:** [[export-design]] and [[Gone Note]].", text)
        self.assertIn("40-principles/act-before-observe.md: [[Gone Note]]", self.out)

    def test_other_notes_go_to_the_project_folder_or_the_inbox(self):
        self.assertEqual(self.props("10-project/my-project.md")["type"], "project")
        self.assertEqual(self.props("00-inbox/an-idea.md")["type"], "inbox")
        self.assertTrue((self.new / "00-inbox" / "random-notes.md").is_file())
        self.assertIn("Random Notes.md -> 00-inbox/random-notes.md", self.out)

    def test_templates_indexes_and_guides_are_not_copied(self):
        names = {p.name for p in self.new.rglob("*.md") if "_meta" not in p.parts}
        for gone in ("design-doc-template.md", "Design Status.md", "UX Flow Reference.md"):
            self.assertNotIn(gone, names)
        for line in ("Templates/ (1 file(s)", "Index/ (1 file(s)", "UX/UX Flow Reference.md", "UX/UX Flow Status.base"):
            self.assertIn(line, self.out)

    def test_the_report_says_what_needs_a_person(self):
        self.assertIn("No summary yet:", self.out)
        self.assertIn("50-designs/export-design/export-design.md", self.out)
        self.assertIn("Tags dropped", self.out)
        self.assertIn("example (", self.out)

    def test_a_second_run_changes_nothing(self):
        before = tree_hash(self.new)
        code, out, _ = self.upgrade()
        self.assertEqual(code, 0)
        self.assertEqual(tree_hash(self.new), before)
        self.assertIn("Copied 0 note(s):", out)
        self.assertIn("Already in the new vault, left as they are:", out)

    def test_a_note_edited_in_the_new_vault_is_not_overwritten(self):
        hub = self.new / "50-designs" / "export-design" / "export-design.md"
        hub.write_text(hub.read_text(encoding="utf-8").replace("summary: ", "summary: Mine now.", 1), encoding="utf-8")
        self.upgrade()
        self.assertIn("summary: Mine now.", hub.read_text(encoding="utf-8"))


class ReviewCases(Upgrade):
    """The cases found in the review of PR 129619."""

    def add(self, rel: str, text: str) -> None:
        path = self.legacy / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        self.before = tree_hash(self.legacy)

    def test_every_review_log_of_a_design_reaches_its_log(self):
        self.add(
            "Designs/_discussions/2026-10-02-export-design-second-round.md",
            '---\nrelated_design: "[[../2026-10-01-export-design]]"\n---\n\n# Discussion Log: second round\n\n## D7\n\n**Topic:** alerting\n\nThe second round text.\n',
        )
        code, out, _ = self.upgrade()
        self.assertEqual(code, 0)
        log = self.read("50-designs/export-design/export-design.log.md")
        self.assertIn("**Topic:** retries", log)
        self.assertIn("The second round text.", log)
        self.assertIn("## Legacy review log: 2026-10-01-export-design", log)
        self.assertIn("## Legacy review log: 2026-10-02-export-design-second-round", log)
        self.assertIn("Folded 1 more review log(s) into a design's log:", out)
        self.assertIn("2026-10-02-export-design-second-round.md -> 50-designs/export-design/export-design.log.md", out)
        self.assertFalse(list((self.new / "50-designs").rglob("*.log-2.md")))
        self.assertNotIn("Names that collided", out)

    def test_an_archived_design_with_the_same_slug_keeps_its_own_folder_log_and_parts(self):
        self.add("Designs/2026-10-01-export.md", "---\ntags: [status/accepted, type/design]\n---\n\n# Export\n\n**Status:** Accepted  \n\n## Context\n\nThe active one.\n")
        self.add("Designs/_archive/2026-09-01-export.md", "---\ntags: [status/abandoned, type/design]\n---\n\n# Export (old)\n\n**Status:** Abandoned  \n\n## Context\n\nThe archived one.\n")
        self.add("Designs/_discussions/2026-10-01-export.md", '---\nrelated_design: "[[../2026-10-01-export]]"\n---\n\n# Log\n\n## D1\n\nActive discussion.\n')
        self.add("Designs/_discussions/2026-09-01-export.md", '---\nrelated_design: "[[../_archive/2026-09-01-export]]"\n---\n\n# Log\n\n## D1\n\nArchived discussion.\n')
        self.add("Designs/_archive/2026-09-02-export-notes.md", '---\numbrella: "[[2026-09-01-export]]"\n---\n\n# Export notes\n\n**Status:** Abandoned  \n\nA part of the archived one.\n')
        code, out, _ = self.upgrade()
        self.assertEqual(code, 0)
        self.assertEqual(self.props("50-designs/export/export.md")["status"], "accepted")
        self.assertEqual(self.props("50-designs/export-2/export-2.md")["status"], "dropped")
        active_log = self.read("50-designs/export/export.log.md")
        archived_log = self.read("50-designs/export-2/export-2.log.md")
        self.assertIn("Active discussion.", active_log)
        self.assertNotIn("Archived discussion.", active_log)
        self.assertIn("Archived discussion.", archived_log)
        part = self.props("50-designs/export-2/export-2.notes.md")
        self.assertEqual(part["parent"], "[[export-2]]")
        self.assertFalse((self.new / "50-designs" / "export" / "export.notes.md").exists())
        self.assertIn("Designs/_archive/2026-09-01-export.md -> export-2", out)

    def test_dropped_properties_are_counted_in_the_report(self):
        code, out, _ = self.upgrade()
        self.assertEqual(code, 0)
        dropped = out.split("Properties dropped")[1]
        self.assertIn("milestone (1 note(s))", dropped)
        self.assertIn("discussions (1 note(s))", dropped)
        self.assertNotIn("status (", dropped)
        self.assertNotIn("milestone", self.read("50-designs/export-design/export-design.md"))

    def test_markdown_links_to_notes_are_rewritten_or_reported(self):
        self.add(
            "Designs/2026-10-08-linked.md",
            "---\ntags: [status/draft, type/design]\n---\n\n# Linked\n\n**Status:** Draft  \n\n## Context\n\n"
            "See [the old one](_archive/2026-09-01-old-thing.md), [a heading](2026-10-01-export-design.md#Context), "
            "[gone](2026-01-01-never-written.md), [the site](https://example.com/page.md), and ![a picture](shots/one.png).\n\n"
            "| Note | Why |\n|---|---|\n| [queue](../ADRs/ADR-0001-use-queue.md) | the decision |\n",
        )
        code, out, _ = self.upgrade()
        self.assertEqual(code, 0)
        body = self.read("50-designs/linked/linked.md")
        self.assertIn("See [[old-thing|the old one]], [[export-design#Context|a heading]], [gone](2026-01-01-never-written.md)", body)
        self.assertIn("[the site](https://example.com/page.md)", body)
        self.assertIn("![a picture](shots/one.png)", body)
        self.assertIn("| [[ADR-0001-use-queue\\|queue]] | the decision |", body)
        self.assertIn("50-designs/linked/linked.md: [gone](2026-01-01-never-written.md)", out)

    def test_a_note_with_a_byte_order_mark_is_still_understood(self):
        path = self.legacy / "Designs" / "2026-10-09-bom.md"
        path.write_bytes(b"\xef\xbb\xbf" + "---\ntags: [status/accepted, type/design]\n---\n\n# Bom\n\n**Status:** Accepted  \n".encode("utf-8"))
        self.before = tree_hash(self.legacy)
        self.assertEqual(self.upgrade()[0], 0)
        self.assertEqual(self.props("50-designs/bom/bom.md")["status"], "accepted")


def case_insensitive_file_system() -> bool:
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "Probe").mkdir()
        return (Path(d) / "probe").exists()


class CaseInsensitive(Upgrade):
    @unittest.skipUnless(case_insensitive_file_system(), "this file system tells L1 from l1")
    def test_a_target_inside_the_legacy_vault_under_another_spelling_is_refused(self):
        spelled = self.legacy.parent / self.legacy.name.upper()
        self.assertTrue(spelled.exists())
        for target in (spelled / "new", spelled, Path(str(self.legacy).swapcase()) / "deep" / "new"):
            with self.subTest(target=str(target)):
                err = io.StringIO()
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                    code = vault_upgrade.main([str(self.legacy), "--to", str(target)])
                self.assertEqual(code, 2)
                self.assertIn("separate folder", err.getvalue())
                self.assertEqual(tree_hash(self.legacy), self.before)

    def test_inside_is_decided_by_the_folder_not_by_the_text(self):
        self.assertTrue(vault_upgrade.is_inside(self.legacy / "a" / "b", self.legacy))
        self.assertTrue(vault_upgrade.is_inside(self.legacy, self.legacy))
        self.assertFalse(vault_upgrade.is_inside(self.legacy.parent / "legacy2", self.legacy))
        self.assertFalse(vault_upgrade.is_inside(self.legacy.parent, self.legacy))


class Safety(Upgrade):
    def test_a_dry_run_writes_nothing_and_lists_the_copy(self):
        code, out, _ = self.upgrade("--dry-run")
        self.assertEqual(code, 0)
        self.assertFalse(self.new.exists())
        self.assertIn("dry run: nothing was written", out)
        self.assertIn("Designs/2026-10-01-export-design.md -> 50-designs/export-design/export-design.md", out)
        self.assertEqual(tree_hash(self.legacy), self.before)

    def test_only_copies_the_named_designs_and_what_belongs_to_them(self):
        code, out, _ = self.upgrade("--only", "export-design")
        self.assertEqual(code, 0)
        self.assertTrue((self.new / "50-designs" / "export-design" / "export-design.retries.md").is_file())
        self.assertFalse((self.new / "50-designs" / "old-thing").exists())
        self.assertFalse((self.new / "50-designs" / "supply-overview").exists())
        self.assertEqual(list((self.new / "60-decisions").glob("*.md")), [])

    def test_bad_folders_are_refused(self):
        cases = [
            ([str(self.legacy), "--to", str(self.legacy / "inside")], "separate folder"),
            ([str(self.legacy), "--to", str(self.legacy)], "separate folder"),
            ([str(self.legacy / "nope"), "--to", str(self.new)], "is not a folder"),
        ]
        full = self.new.parent / "full"
        full.mkdir()
        (full / "something.txt").write_text("x", encoding="utf-8")
        cases.append(([str(self.legacy), "--to", str(full)], "is not empty"))
        plain = self.new.parent / "plain"
        plain.mkdir()
        cases.append(([str(plain), "--to", str(self.new)], "does not look like a legacy design vault"))
        for argv, message in cases:
            with self.subTest(argv=argv[-1]):
                err = io.StringIO()
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                    code = vault_upgrade.main(argv)
                self.assertEqual(code, 2)
                self.assertIn(message, err.getvalue())
        self.assertEqual(tree_hash(self.legacy), self.before)

    def test_a_v2_vault_is_not_a_legacy_vault(self):
        self.upgrade()
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            code = vault_upgrade.main([str(self.new), "--to", str(self.new.parent / "again")])
        self.assertEqual(code, 2)
        self.assertIn("already a schema v2 vault", err.getvalue())


class LegacyStatuses(unittest.TestCase):
    def test_every_legacy_status_maps_to_a_status_in_the_schema(self):
        """The map turns old words into new ones, so it is not a copy of the list. Its targets must be in the list."""
        self.assertLessEqual(set(vault_upgrade.STATUS_MAP.values()), vault.STATUSES)


if __name__ == "__main__":
    unittest.main()
