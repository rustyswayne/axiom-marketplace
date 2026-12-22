# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Tests for plan_check.py in axiom-design (stdlib only).

    uv run scripts/test_plan_check.py
"""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGIN = REPO_ROOT / "plugins" / "axiom-design"
sys.path.insert(0, str(PLUGIN / "scripts"))

import plan_check  # noqa: E402
import vault  # noqa: E402

SLUG = "nightly-export"
TEMPLATE = PLUGIN / "assets" / "vault" / "managed" / "_meta" / "templates" / "plan.md"

FRONT = f"""---
type: part
status: draft
summary: The plan for the nightly export.
parent: "[[{SLUG}]]"
created: 2026-12-02
tags: []
---

# Plan: nightly export

## TL;DR
- Shape: an epic of two features.

"""


def feature(fid: str, covers: str = f"[[{SLUG}.job]]", outcome: str = "Finance has yesterday's occupancy by 06:00.") -> str:
    n = fid[1:]
    return f"""## {fid}

**Outcome:** {outcome}

**In scope:** The export job and its schedule.

**Out of scope:** The reconciliation report.

**Deployable check:** The job is off until its flag is set, so main deploys with no change in behavior.

**Verify:** `uv run pytest tests/test_export.py`

**Covers:** {covers}

| Task | Commit intent | Serves | Files | Test |
|---|---|---|---|---|
| T{n}.1 | Add the export query | The export job | `app/export.py` | `tests/test_export.py` |
| T{n}.2 | Schedule the job behind a flag | The schedule | new: `app/schedule.py` | none: covered by T{n}.1 |

"""


def features_table(*rows: tuple[str, str]) -> str:
    lines = ["## Features", "", "| ID | Outcome | Depends on | ADO |", "|---|---|---|---|"]
    lines += [f"| {fid} | An outcome | {dep} | |" for fid, dep in rows]
    return "\n".join(lines) + "\n\n"


GOOD = FRONT + features_table(("F1", "none"), ("F2", "F1")) + feature("F1") + feature("F2", covers=f"[[{SLUG}.reconcile]] and [[REQ-001-daily-export]]")


class PlanCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "v"
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            self.assertEqual(vault.main([str(self.root), "init"]), 0, out.getvalue())
        self.folder = self.root / "50-designs" / SLUG
        self.folder.mkdir(parents=True)
        self.write(f"50-designs/{SLUG}/{SLUG}.md", f'---\ntype: design\nstatus: accepted\nsummary: A nightly export.\nimplements:\n  - "[[REQ-001-daily-export]]"\n---\n\n# Export\n')
        self.write("30-requirements/REQ-001-daily-export.md", "---\ntype: requirement\nstatus: accepted\nsummary: Finance has the rows by 06:00.\n---\n\n# REQ\n")
        for part in ("job", "reconcile"):
            self.write(
                f"50-designs/{SLUG}/{SLUG}.{part}.md",
                f'---\ntype: part\nstatus: accepted\nsummary: The {part} part.\nparent: "[[{SLUG}]]"\n---\n\n# {part}\n\n## Acceptance\n- [ ] It works.\n',
            )
        self.plan = self.folder / f"{SLUG}.plan.md"

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def check(self, text: str) -> tuple[str, str, dict]:
        self.plan.write_text(text, encoding="utf-8")
        errors, warnings, summary = plan_check.check(self.plan)
        return "\n".join(errors), "\n".join(warnings), summary


class Structure(PlanCase):
    def test_a_complete_plan_is_clean_and_an_epic_is_named(self):
        errors, warnings, summary = self.check(GOOD)
        self.assertEqual((errors, warnings), ("", ""))
        self.assertEqual(summary["shape"], "epic of 2 features")
        self.assertEqual(summary["tasks"], 4)
        self.assertEqual(summary["covers"], ["nightly-export.job", "nightly-export.reconcile", "req-001-daily-export"])

    def test_a_single_feature_is_not_an_epic(self):
        text = FRONT + features_table(("F1", "none")) + feature("F1", covers=f"[[{SLUG}.job]], [[{SLUG}.reconcile]], [[REQ-001-daily-export]]")
        errors, warnings, summary = self.check(text)
        self.assertEqual((errors, warnings), ("", ""))
        self.assertEqual(summary["shape"], "one feature")

    def test_the_unfilled_template_fails_on_every_field_it_left_blank(self):
        text = TEMPLATE.read_text(encoding="utf-8").replace("[[design-slug]]", f"[[{SLUG}]]")
        errors, _, _ = self.check(text)
        for label in ("Outcome", "In scope", "Out of scope", "Deployable check", "Verify", "Covers"):
            self.assertIn(f"F1 has no **{label}:**", errors)
        self.assertIn("T1.1 has no commit intent", errors)
        self.assertIn("T1.1 serves nothing in F1's scope", errors)
        self.assertIn("T1.1 names no files", errors)
        self.assertIn("T1.1 names no test", errors)

    def test_each_missing_piece_is_named(self):
        text = GOOD.replace("**Deployable check:** The job is off until its flag is set, so main deploys with no change in behavior.\n\n", "", 1)
        text = text.replace("| T1.2 | Schedule the job behind a flag | The schedule | new: `app/schedule.py` | none: covered by T1.1 |", "| T1.2 | Schedule the job | | | |")
        errors, _, _ = self.check(text)
        self.assertIn("F1 has no **Deployable check:**", errors)
        self.assertIn("T1.2 serves nothing in F1's scope", errors)
        self.assertIn("T1.2 names no files", errors)
        self.assertIn("T1.2 names no test", errors)
        self.assertNotIn("F2 has no", errors)

    def test_a_feature_needs_tasks_a_section_and_a_table_row(self):
        no_tasks = feature("F2").split("| Task |")[0]
        errors, _, _ = self.check(FRONT + features_table(("F1", "none"), ("F2", "F1"), ("F3", "none")) + feature("F1") + no_tasks + feature("F4"))
        self.assertIn("F2 has no tasks", errors)
        self.assertIn("F3 is in the Features table but has no '## F3' section", errors)
        self.assertIn("'## F4' has no row in the Features table", errors)

    def test_a_repeated_or_decorated_feature_heading_is_an_error(self):
        twice = FRONT + features_table(("F1", "none")) + feature("F1") + feature("F1", outcome="A second F1.")
        errors, _, _ = self.check(twice)
        self.assertIn("'## F1' appears 2 times; only the first is checked", errors)
        named = (FRONT + features_table(("F1", "none")) + feature("F1")).replace("## F1\n", "## F1: Nightly export\n", 1)
        errors, _, _ = self.check(named)
        self.assertIn("the heading '## F1: Nightly export' must be exactly '## F1'", errors)
        self.assertIn("F1 is in the Features table but has no '## F1' section", errors)

    def test_the_plan_is_a_part_with_a_parent(self):
        errors, _, _ = self.check(GOOD.replace("type: part", "type: design").replace(f'parent: "[[{SLUG}]]"\n', ""))
        self.assertIn("type: part", errors)
        self.assertIn("the plan has no parent", errors)


class Dependencies(PlanCase):
    def plan_with(self, *rows: tuple[str, str]) -> str:
        return FRONT + features_table(*rows) + "".join(feature(fid) for fid, _ in rows)

    def test_a_feature_depends_only_on_earlier_features(self):
        errors, _, _ = self.check(self.plan_with(("F1", "F2"), ("F2", "none"), ("F3", "F3"), ("F4", "F9"), ("F5", "the API")))
        self.assertIn("F1 depends on F2, a later feature", errors)
        self.assertIn("F3 depends on itself", errors)
        self.assertIn("F4 depends on F9, which the plan doesn't define", errors)
        self.assertIn("F5 depends on 'the API', which is not a feature ID or 'none'", errors)

    def test_several_earlier_dependencies_are_fine(self):
        errors, _, _ = self.check(self.plan_with(("F1", "none"), ("F2", "F1"), ("F3", "F1, F2")))
        self.assertNotIn("depends on", errors)


class Coverage(PlanCase):
    def test_what_the_design_promised_but_no_feature_covers_is_a_warning(self):
        text = FRONT + features_table(("F1", "none")) + feature("F1")
        errors, warnings, _ = self.check(text)
        self.assertEqual(errors, "")
        self.assertIn(f"the part [[{SLUG}.reconcile]] has acceptance criteria, but no feature covers it", warnings)
        self.assertIn("the design implements [[REQ-001-daily-export]], but no feature covers it", warnings)
        self.assertNotIn(f"[[{SLUG}.job]]", warnings)

    def test_covers_must_link_real_notes(self):
        text = FRONT + features_table(("F1", "none")) + feature("F1", covers="the export job")
        self.assertIn("F1's **Covers:** links no design part or requirement", self.check(text)[0])
        text = FRONT + features_table(("F1", "none")) + feature("F1", covers="[[not-a-note]]")
        self.assertIn("Covers links [[not-a-note]], which is not a note in the vault", self.check(text)[1])

    def test_an_outcome_of_two_sentences_may_be_two_features(self):
        text = FRONT + features_table(("F1", "none")) + feature("F1", outcome="Finance has the rows by 06:00. Admins can rerun a day.")
        self.assertIn("F1's outcome is more than one sentence", self.check(text)[1])


class Cli(PlanCase):
    def run_cli(self, *argv: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = plan_check.main(list(argv))
        return code, out.getvalue()

    def test_exit_codes_and_the_report(self):
        self.plan.write_text(GOOD, encoding="utf-8")
        code, out = self.run_cli(str(self.plan))
        self.assertEqual(code, 0)
        self.assertIn("Shape: epic of 2 features; 4 task(s)", out)
        self.assertIn("Result: CLEAN", out)
        self.plan.write_text(GOOD.replace("**Verify:** `uv run pytest tests/test_export.py`\n\n", "", 1), encoding="utf-8")
        code, out = self.run_cli(str(self.plan), "--json")
        self.assertEqual(code, 1)
        self.assertIn('"F1 has no **Verify:**"', out)
        self.assertEqual(self.run_cli(str(self.folder / "missing.md"))[0], 2)
        self.assertEqual(self.run_cli()[0], 2)

    def test_the_good_plan_also_passes_the_vault_lint(self):
        self.plan.write_text(GOOD, encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = vault.main([str(self.root), "lint"])
        self.assertEqual(code, 0, out.getvalue())


if __name__ == "__main__":
    unittest.main()
