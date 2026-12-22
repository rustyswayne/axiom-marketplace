# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Check an implementation plan note for structure and scope.

    uv run "${CLAUDE_PLUGIN_ROOT}/scripts/plan_check.py" "<vault>/50-designs/{slug}/{slug}.plan.md" [--json]

A plan is a part of a design in a schema v2 vault. It breaks the design into features
and tasks by logical scope:

* a **feature** is one unit of work with a stated scope that deploys alone (one ADO work
  item, one branch, one PR);
* a **task** is one logical step inside a feature (one commit);
* a plan with more than one feature is an **epic**, which exists only in the vault.

The plan has a ``## Features`` table (ID, Outcome, Depends on, ADO), then one ``## F1``
section per feature with these field lines, and a task table:

    **Outcome:**           one sentence: what someone can do once this is deployed
    **In scope:**          what the feature changes
    **Out of scope:**      what it leaves alone
    **Deployable check:**  why main is safe to deploy after it merges
    **Verify:**            the command or test that proves it
    **Covers:**            links to the design parts or requirements it delivers

    | Task | Commit intent | Serves | Files | Test |

This script checks that structure. It counts nothing: no files, lines, or hours. Size is
settled in design review by asking whether the design is one feature or an epic.

Errors: a missing or unfilled field, a feature with no tasks, a task that says nothing
about what it serves, which files it changes, or how it is tested, a feature that depends
on a later or unknown feature, and a Features table that does not match the sections.
Warnings: an outcome of more than one sentence, a design part with acceptance criteria
that no feature covers, a requirement the design implements that no feature covers, and a
Covers link to a note that does not exist.

Exit codes: 0 = no errors (warnings allowed), 1 = errors found, 2 = bad invocation.
The script only reads. Standard library only.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import vault as vault_kit  # noqa: E402  (the shared vault.py in this folder)

FEATURE_RE = re.compile(r"^F(\d+)$")
TASK_RE = re.compile(r"^T(\d+)\.(\d+)$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
FIELD_RE = re.compile(r"^\*\*([^*]+?):\*\*\s*(.*)$")
REQUIRED_FIELDS = ("outcome", "in scope", "out of scope", "deployable check", "verify", "covers")
TASK_COLUMNS = ("commit intent", "serves", "files", "test")
TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "vault" / "managed" / "_meta" / "templates" / "plan.md"


def split_row(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def tables(lines: list[str]) -> list[list[dict[str, str]]]:
    """Every Markdown table in ``lines`` as a list of {header: cell} rows."""
    out, i = [], 0
    while i < len(lines):
        if lines[i].strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
            header = [h.lower() for h in split_row(lines[i])]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                cells = split_row(lines[j])
                rows.append({header[k]: cells[k] if k < len(cells) else "" for k in range(len(header))})
                j += 1
            out.append(rows)
            i = j
        else:
            i += 1
    return out


def all_sections(lines: list[str]) -> list[tuple[str, list[str]]]:
    """(title, lines) for every ``## Title`` section, in order (code fences skipped)."""
    out: list[tuple[str, list[str]]] = []
    open_section, in_fence = False, False
    for line in lines:
        if line.strip().startswith(("```", "~~~")):
            in_fence = not in_fence
        m = None if in_fence else HEADING_RE.match(line)
        if m and len(m.group(1)) == 2:
            out.append((m.group(2).strip(), []))
            open_section = True
        elif m and len(m.group(1)) == 1:
            open_section = False
        elif open_section:
            out[-1][1].append(line)
    return out


def sections(lines: list[str]) -> dict[str, list[str]]:
    """``## Title`` -> the lines of that section. A repeated title keeps its first section."""
    out: dict[str, list[str]] = {}
    for title, body in all_sections(lines):
        out.setdefault(title, body)
    return out


def heading_problems(lines: list[str]) -> list[str]:
    """A feature heading must be exactly ``## F1``, and each one must appear once."""
    problems: list[str] = []
    titles = [title for title, _ in all_sections(lines)]
    for title in sorted({t for t in titles if FEATURE_RE.match(t) and titles.count(t) > 1}):
        problems.append(f"'## {title}' appears {titles.count(title)} times; only the first is checked. Give each feature its own number")
    for title in titles:
        named = re.match(r"^(F\d+)\b.+", title)
        if named and not FEATURE_RE.match(title):
            problems.append(f"the heading '## {title}' must be exactly '## {named.group(1)}'; put the name in its Outcome")
    return problems


def fields(lines: list[str]) -> dict[str, str]:
    """``**Name:** value`` fields. A value runs on over the lines below it, up to a blank
    line that is followed by another field, a table, or the end."""
    out: dict[str, str] = {}
    name = None
    for line in lines:
        stripped = line.strip()
        m = FIELD_RE.match(stripped)
        if m:
            name = m.group(1).strip().lower()
            out[name] = m.group(2).strip()
        elif stripped.startswith("|"):
            name = None
        elif name and stripped:
            out[name] = (out[name] + " " + stripped).strip()
    return out


def template_defaults() -> set[str]:
    """The placeholder text of the plan template's fields, which does not count as filled in."""
    try:
        lines = TEMPLATE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return set()
    return {value for value in fields(lines).values() if value}


def sentence_count(text: str) -> int:
    plain = re.sub(r"`[^`]*`|\[\[[^\]]*\]\]", "x", text)
    return len([s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\[])", plain.strip()) if s.strip()])


def check(plan: Path) -> tuple[list[str], list[str], dict]:
    errors: list[str] = []
    warnings: list[str] = []
    text = plan.read_text(encoding="utf-8-sig", errors="replace")
    fm, body = vault_kit.parse_frontmatter(text)
    lines = body.splitlines()
    secs = sections(lines)
    defaults = template_defaults()

    errors.extend(heading_problems(lines))
    if fm.get("type") != "part":
        errors.append("the plan is a part: its properties need type: part")
    if not vault_kit.link_targets(fm.get("parent")):
        errors.append("the plan has no parent: link the design hub")

    # ---- the Features table
    listed: list[str] = []
    depends: dict[str, list[str]] = {}
    if "Features" not in secs:
        errors.append("missing section '## Features'")
    else:
        for table in tables(secs["Features"]):
            for row in table:
                fid = (row.get("id") or "").strip().strip("*")
                if not FEATURE_RE.match(fid):
                    continue
                if fid in listed:
                    errors.append(f"{fid} is listed twice in the Features table")
                    continue
                listed.append(fid)
                raw = row.get("depends on", "")
                depends[fid] = re.findall(r"\bF\d+\b", raw)
                if not depends[fid] and raw.strip().lower() not in ("", "none", "-", "n/a"):
                    errors.append(f"{fid} depends on '{raw.strip()}', which is not a feature ID or 'none'")
        if not listed:
            errors.append("the Features table has no rows with F# IDs")

    # ---- dependencies: only on features listed earlier
    order = {fid: i for i, fid in enumerate(listed)}
    for fid in listed:
        for dep in depends[fid]:
            if dep == fid:
                errors.append(f"{fid} depends on itself")
            elif dep not in order:
                errors.append(f"{fid} depends on {dep}, which the plan doesn't define")
            elif order[dep] > order[fid]:
                errors.append(f"{fid} depends on {dep}, a later feature; a feature can depend only on earlier ones")

    # ---- one section per feature
    feature_sections = [title for title in secs if FEATURE_RE.match(title)]
    for fid in listed:
        if fid not in feature_sections:
            errors.append(f"{fid} is in the Features table but has no '## {fid}' section")
    for fid in feature_sections:
        if fid not in listed:
            errors.append(f"'## {fid}' has no row in the Features table")

    covered: set[str] = set()
    task_count = 0
    for fid in feature_sections:
        sec = secs[fid]
        got = fields(sec)
        for name in REQUIRED_FIELDS:
            value = got.get(name, "")
            if not value or value in defaults:
                errors.append(f"{fid} has no **{name[0].upper() + name[1:]}:**")
        outcome = got.get("outcome", "")
        if outcome and outcome not in defaults and sentence_count(outcome) > 1:
            warnings.append(f"{fid}'s outcome is more than one sentence; if it needs two, it may be two features")
        links = vault_kit.link_targets(got.get("covers", "")) if "[[" in got.get("covers", "") else []
        if got.get("covers") and got["covers"] not in defaults and not links:
            errors.append(f"{fid}'s **Covers:** links no design part or requirement")
        covered |= {t.split("/")[-1].lower() for t in links}

        rows = [row for table in tables(sec) for row in table if "task" in row]
        tasks = [row for row in rows if TASK_RE.match(row["task"].strip().strip("*"))]
        if not tasks:
            errors.append(f"{fid} has no tasks")
        seen: set[str] = set()
        for row in tasks:
            tid = row["task"].strip().strip("*")
            task_count += 1
            if tid in seen:
                errors.append(f"{tid} is listed twice")
            seen.add(tid)
            if TASK_RE.match(tid).group(1) != fid[1:]:
                warnings.append(f"{tid} sits under {fid}; its number should start with {fid[1:]}.")
            for column in TASK_COLUMNS:
                if not row.get(column, "").strip():
                    errors.append(
                        {
                            "commit intent": f"{tid} has no commit intent",
                            "serves": f"{tid} serves nothing in {fid}'s scope",
                            "files": f"{tid} names no files",
                            "test": f"{tid} names no test (write 'none:' and the reason if there is none)",
                        }[column]
                    )

    # ---- coverage: what the design promised, against what the features deliver
    uncovered_parts: list[str] = []
    uncovered_reqs: list[str] = []
    missing_links: list[str] = []
    root = plan.parent.parent.parent
    if plan.parent.parent.name == "50-designs" and (root / "_meta" / "vault.json").is_file():
        v = vault_kit.Vault(root)
        for name in sorted(covered):
            if not v.resolve(name):
                missing_links.append(name)
        design = v.resolve(plan.parent.name)
        for note in v.notes:
            in_folder = note.path.parent == plan.parent
            if in_folder and note.type == "part" and note.path != plan and re.search(r"^## Acceptance\s*$", note.body, re.M):
                if re.search(r"^\s*- \[[ xX]\]", note.body, re.M) and note.name.lower() not in covered:
                    uncovered_parts.append(note.name)
        if design:
            for target in design.rels.get("implements", []):
                req = v.resolve(target)
                if req and req.type == "requirement" and req.name.lower() not in covered:
                    uncovered_reqs.append(req.name)
    for name in missing_links:
        warnings.append(f"Covers links [[{name}]], which is not a note in the vault")
    for name in uncovered_parts:
        warnings.append(f"the part [[{name}]] has acceptance criteria, but no feature covers it")
    for name in uncovered_reqs:
        warnings.append(f"the design implements [[{name}]], but no feature covers it")

    summary = {
        "features": len(feature_sections),
        "tasks": task_count,
        "shape": "one feature" if len(feature_sections) <= 1 else f"epic of {len(feature_sections)} features",
        "covers": sorted(covered),
    }
    return errors, warnings, summary


def render(plan: Path, errors: list[str], warnings: list[str], summary: dict) -> str:
    out = [f"Plan check: {plan.stem}", ""]
    out.append(f"Shape: {summary['shape']}; {summary['tasks']} task(s)")
    out.append("Covers: " + (", ".join(summary["covers"]) or "nothing"))
    out.append("")
    out.append(f"Errors: {len(errors)}")
    out += [f"  - {e}" for e in errors]
    out.append(f"Warnings: {len(warnings)}")
    out += [f"  - {w}" for w in warnings]
    out.append("")
    out.append("Result: " + ("CLEAN" if not errors else "FIX ERRORS BEFORE THE PLAN IS PROPOSED"))
    return "\n".join(out)


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    plan = Path(args[0]).expanduser().resolve()
    if not plan.is_file():
        print(f"not a file: {plan}", file=sys.stderr)
        return 2
    errors, warnings, summary = check(plan)
    if "--json" in argv:
        print(json.dumps({"errors": errors, "warnings": warnings, "summary": summary}, indent=2))
    else:
        print(render(plan, errors, warnings, summary))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
