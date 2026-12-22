# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Create a UX flow note in a schema v2 vault, from the ux-flow skill's templates.

    uv run "${CLAUDE_PLUGIN_ROOT}/scripts/ux_flow_note.py" hub --vault "<vault>" --slug supply-overview --title "Supply overview" --area supply
    uv run "${CLAUDE_PLUGIN_ROOT}/scripts/ux_flow_note.py" 3   --vault "<vault>" --slug supply-overview --title "Supply overview" --area supply

``hub`` writes the UX hub, ``1`` to ``6`` write a stage note. In a v2 vault a UX flow lives
in its design's folder, as parts of that design:

    50-designs/{slug}/{slug}.md                  the design hub (created as a stub if missing)
    50-designs/{slug}/{slug}.log.md              the design's log (created if missing)
    50-designs/{slug}/{slug}.ux.md               the UX hub
    50-designs/{slug}/{slug}.ux-N-{name}.md      the six stage notes

There is one set of templates, in ``skills/ux-flow/assets/templates/``, written for the
legacy layout. This script turns one into a v2 note: v2 properties (``type: part``,
``parent``, lowercase ``status``, no status or type tags), names without dates, no
``**Status:**``, ``**Date:**`` or ``**Project:**`` line, no Status History, and principles
cited by note name. Everything else in the template is kept as it is, so the two layouts
cannot drift apart.

It never overwrites a note. A stage note needs the UX hub, and the stage before it must
be accepted. ``--area`` must be one of the vault's areas when the vault lists any.

Exit codes: 0 = written, 2 = bad arguments, or the note could not be written (the message
says why). Standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import vault as vault_kit  # noqa: E402  (the shared vault.py in this folder: it reads the schema file)

STAGES = {1: "roles", 2: "tasks", 3: "content", 4: "ia", 5: "flows", 6: "brief"}
STAGE_TITLES = {
    1: "Roles & personas",
    2: "Goals & tasks",
    3: "Content inventory",
    4: "Information architecture",
    5: "User flows",
    6: "Design brief",
}
TEMPLATES = Path(__file__).resolve().parent.parent / "skills" / "ux-flow" / "assets" / "templates"
SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
# Body lines that hold what a v2 note keeps in its properties.
DROPPED_FIELDS = re.compile(r"^\*\*(Status|Date|Project|Primary role):\*\*.*\n", re.M)
GATE_OPEN = vault_kit.GATE_OPEN  # from _meta/schema.json
STATUS_HISTORY = re.compile(r"\n(?:---\n+)?## Status History\n.*\Z", re.S)
HUB_STAGE_ROW = re.compile(r"^\| (\d) \| ([^|]+?) \| \[\[([^\]]+)\]\] \| Not started \| \| \|$", re.M)


class NoteError(Exception):
    """The note cannot be written; the message says why."""


def quoted(text: str) -> str:
    """A YAML double-quoted scalar. Titles may hold a colon, which YAML needs quoted."""
    return '"' + text.replace("\\", "\\\\").replace('"', "'") + '"'


def split_template(text: str) -> tuple[str, str]:
    """(frontmatter, body) of a template."""
    if not text.startswith("---\n"):
        raise NoteError("the template has no frontmatter")
    end = text.index("\n---\n", 4)
    return text[4:end], text[end + 5:]


def frontmatter(kind: str, slug: str, title: str, area: str | None, today: str) -> str:
    """The v2 properties for the UX hub (``kind`` is ``hub``) or a stage note (``1`` to ``6``)."""
    tags = f"[area/{area}]" if area else "[]"
    lines = ["type: part", "status: draft"]
    if kind == "hub":
        lines.append(f"summary: {quoted(f'UX flow for {title}: six stage notes, each approved before the next one starts.')}")
    else:
        stage = int(kind)
        lines.append(f"summary: {quoted(f'Stage {stage} of the {title} UX flow: {STAGE_TITLES[stage].lower()}.')}")
    lines += [f'parent: "[[{slug}]]"', f"created: {today}", f"tags: {tags}"]
    if kind == "hub":
        lines += ["current_stage: 1", 'primary_role: ""']
    else:
        stage = int(kind)
        before = f"{slug}.ux" if stage == 1 else f"{slug}.ux-{stage - 1}-{STAGES[stage - 1]}"
        lines += [
            "depends_on:",
            f'  - "[[{before}]]"',
            "implements: []",
            f"stage: {stage}",
            f"stage_name: {STAGE_TITLES[stage]}",
            'primary_role: ""',
            'approved_by: ""',
            'approved_on: ""',
        ]
    return "\n".join(lines)


def body_for_v2(body: str, kind: str, slug: str, title: str) -> str:
    """The template's body with the legacy layout's names, status lines, and links replaced."""
    body = STATUS_HISTORY.sub("\n", body)
    body = DROPPED_FIELDS.sub("", body)

    # Names: no dates, and the UX notes hang off the design's slug.
    body = re.sub(r"YYYY-MM-DD-\{slug\}-([1-6]-(?:roles|tasks|content|ia|flows|brief))", r"{slug}.ux-\1", body)
    body = body.replace("YYYY-MM-DD-{slug}", "{slug}.ux")

    # Principles: one note each in 40-principles/, cited by name.
    body = re.sub(r"\[\[UX Principles#P\d+\\?\|P\d+\]\]", "[[principle-name]]", body)
    body = body.replace(
        "a product principle from [[UX Principles]] decides, and the reason cites it",
        "a product principle (a note in `40-principles/`) decides, and the reason cites it by name",
    )
    body = body.replace(
        "proposed as a candidate principle in [[UX Principles]] (an edit to that note, so ask first)",
        "proposed as a candidate principle (a new `proposed` note in `40-principles/`, so ask first)",
    )
    body = body.replace(
        "[each one as `[[principle-name]]` and its name,",
        "[each one as a link to its note, such as `[[principle-name]]`,",
    )
    # The legacy companion note does not exist in a v2 vault.
    body = re.sub(
        r"\[The `_ux/` companion entry this brief creates, e\.g\. \[\[[^\]]*\]\], and its Claude Design planning prompt\.",
        "[The Claude Design planning prompt.",
        body,
    )
    body = body.replace("## Review this\n", "## TL;DR\n")

    if kind == "hub":
        body = body.replace(" How the process works is in [[UX Flow Process Guide]].", "")
        body = body.replace("![[UX Flow Status.base#This feature]]", "![[90-views/ux-flow.base#This feature]]")
        body = body.replace(
            "| # | Stage | Note | Status | Approved by | Approved on |\n|---|---|---|---|---|---|\n",
            "| # | Stage | Note |\n|---|---|---|\n",
        )
        body = HUB_STAGE_ROW.sub(r"| \1 | \2 | `\3` |", body)
        body = re.sub(
            r'^"Not started" means the note doesn\'t exist yet\..*$',
            "A name in backticks is a stage note that doesn't exist yet. Make it a link when the note is created. "
            "A stage note is `draft` while it's written, `proposed` when it's waiting at its gate, and `accepted` "
            "once a person approves it. Each note's `status` property holds that, and the view below shows it. "
            "The next stage starts only after the previous one is accepted.",
            body,
            flags=re.M,
        )

    body = body.replace("[Feature title]", title).replace("{slug}", slug)
    return body.lstrip("\n")


def render(kind: str, slug: str, title: str, area: str | None, today: str) -> str:
    """The full text of the v2 note."""
    name = "ux-flow-hub-template.md" if kind == "hub" else f"ux-flow-{kind}-{STAGES[int(kind)]}-template.md"
    template = (TEMPLATES / name).read_text(encoding="utf-8").replace("\r\n", "\n")
    _, body = split_template(template)
    return f"---\n{frontmatter(kind, slug, title, area, today)}\n---\n\n{body_for_v2(body, kind, slug, title)}"


def note_name(kind: str, slug: str) -> str:
    return f"{slug}.ux" if kind == "hub" else f"{slug}.ux-{kind}-{STAGES[int(kind)]}"


def design_stub(slug: str, title: str, area: str | None, today: str) -> str:
    """A draft design hub, for a UX flow that starts before its design is written."""
    tags = f"[area/{area}]" if area else "[]"
    return f"""---
type: design
status: draft
summary: {quoted(f'{title}. The UX flow comes first; the design is not written yet.')}
owner:
created: {today}
tags: {tags}
depends_on: []
implements: []
decided_by: []
related: []
ado: []
---

# {title}

## TL;DR
- The UX flow for this design is in progress. The design itself is not written yet.

## Parts

| Part | Summary |
|---|---|
| [[{slug}.ux]] | The UX flow: roles, tasks, content, information architecture, flows, and the design brief |

## Open questions
- [ ] Who owns this design?

## Log
[[{slug}.log]]
"""


def log_stub(slug: str, today: str) -> str:
    return f"""---
type: log
parent: "[[{slug}]]"
---

# Log: {slug}

One line per decision or change. No verbatim old text.

| ID | Date | Change | Why | Who |
|---|---|---|---|---|
| R01 | {today} | UX flow started | | |
"""


def status_of(note: Path) -> str:
    """The ``status`` property of a note, lowercase, or ``""``."""
    head = note.read_text(encoding="utf-8-sig", errors="replace").split("\n---", 1)[0]
    found = re.search(r"^status:[ \t]*(\S+)", head, re.M)
    return found.group(1).strip("\"'").lower() if found else ""


def known_areas(vault: Path) -> list[str]:
    """The areas in the vault's ``_meta/vault.json``; ``[]`` when it lists none."""
    try:
        config = json.loads((vault / "_meta" / "vault.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    areas = config.get("areas") if isinstance(config, dict) else None
    return [str(a) for a in areas] if isinstance(areas, list) else []


def check_gate(folder: Path, slug: str, stage: int) -> None:
    """A stage after the first is created only once a person has accepted the one before it."""
    if stage == 1:
        return
    before = folder / f"{note_name(str(stage - 1), slug)}.md"
    if not before.exists():
        raise NoteError(f"stage {stage - 1} has no note yet; a stage starts after the one before it is accepted")
    status = status_of(before)
    if status not in GATE_OPEN:
        raise NoteError(
            f"stage {stage - 1} is {status or 'not accepted'}; a stage starts after a person accepts the one before it"
        )


def create(kind: str, vault: Path, slug: str, title: str, area: str | None, today: str) -> list[str]:
    """Write the note (and, for the hub, a missing design stub and log). Returns what it did."""
    if not (vault / "_meta" / "vault.json").is_file():
        raise NoteError(f"{vault} is not a schema v2 vault (no _meta/vault.json). In a legacy vault, copy the template.")
    if not SLUG_RE.match(slug) or re.match(r"\d{4}-\d{2}-\d{2}", slug):
        raise NoteError(f"'{slug}' is not a slug: use lowercase words joined by hyphens, with no date")
    areas = known_areas(vault)
    if area and areas and area not in areas:
        raise NoteError(f"'{area}' is not an area of this vault; its _meta/vault.json lists: {', '.join(areas)}")
    folder = vault / "50-designs" / slug
    target = folder / f"{note_name(kind, slug)}.md"
    if target.exists():
        raise NoteError(f"{target} already exists; it was not changed")

    notes: list[str] = []
    writes: list[tuple[Path, str]] = []
    if kind == "hub":
        if not (folder / f"{slug}.md").exists():
            writes.append((folder / f"{slug}.md", design_stub(slug, title, area, today)))
        else:
            notes.append(f"note: add a Parts row for [[{slug}.ux]] to {slug}.md (ask its owner first)")
        if not (folder / f"{slug}.log.md").exists():
            writes.append((folder / f"{slug}.log.md", log_stub(slug, today)))
    else:
        stage = int(kind)
        if not (folder / f"{slug}.ux.md").exists():
            raise NoteError(f"the UX hub {slug}.ux.md does not exist yet; run this script with 'hub' first")
        check_gate(folder, slug, stage)
    writes.append((target, render(kind, slug, title, area, today)))

    folder.mkdir(parents=True, exist_ok=True)
    wrote: list[str] = []
    for path, text in writes:
        path.write_text(text, encoding="utf-8", newline="\n")
        wrote.append(f"wrote {path.relative_to(vault).as_posix()}")
    return wrote + notes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("kind", choices=["hub", "1", "2", "3", "4", "5", "6"], help="the UX hub, or a stage number")
    parser.add_argument("--vault", required=True, help="the vault folder (the 'vault:' line from find_vault.py)")
    parser.add_argument("--slug", required=True, help="the design's slug: lowercase words joined by hyphens")
    parser.add_argument("--title", required=True, help="the feature's title, as people say it")
    parser.add_argument("--area", help="an area from the vault's _meta/vault.json, used as the tag area/{name}")
    parser.add_argument("--date", help="the created date, YYYY-MM-DD (default: today)")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    today = args.date or dt.date.today().isoformat()
    try:
        done = create(args.kind, Path(args.vault).expanduser().resolve(), args.slug, args.title.strip(), args.area, today)
    except (NoteError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for line in done:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
