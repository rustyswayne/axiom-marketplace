# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Copy a legacy design vault into a new schema v2 vault.

    uv run "${CLAUDE_PLUGIN_ROOT}/scripts/vault_upgrade.py" "<legacy vault>" --to "<new vault>" --dry-run
    uv run "${CLAUDE_PLUGIN_ROOT}/scripts/vault_upgrade.py" "<legacy vault>" --to "<new vault>" [--only slug,slug]

The legacy vault is only read: nothing in it is changed, moved, or deleted, so it stays as
the rollback. The new vault is created with ``vault.py init`` if it is not one yet. A note
that already exists in the new vault is left alone, so a second run adds only what is
missing.

What goes where:

    Designs/{date}-{slug}.md (also _archive/, Deferred/)  50-designs/{slug}/{slug}.md
      its "## Implementation Plan" section                50-designs/{slug}/{slug}.plan.md
      its "## Status History" table                       into {slug}.log.md
    a design with "umbrella:" pointing at another         a part of that design: {hub}.{slug}.md
    Designs/_discussions/...                              {slug}.log.md (kept as written)
    Designs/_snippets/...                                 {slug}.snippets.md
    Designs/_ux/...                                       {slug}.ux-companion.md
    ADRs/ADR-nnn-{slug}.md                                60-decisions/ (name and number kept)
    UX/{date}-{slug}/                                     50-designs/{slug}/{slug}.ux.md and .ux-N-{stage}.md
    UX/UX Principles.md                                   one note per principle in 40-principles/
    +/                                                    00-inbox/
    a root note tagged type/project                       10-project/
    Index/, Templates/, the UX guide notes and view       not copied (views and the plugin replace them)
    anything else                                         00-inbox/, listed for review

Status comes from the legacy status (property, ``**Status:**`` line, or tag) and goes into
the ``status`` property only. Dates leave the names and go into ``created``. Links are
rewritten to the new names. Every copied note has ``legacy: true``: lint warns about its
missing summary where it would fail a new note, until an owner writes one.

The report says what was copied, what was not, and what needs a person: notes with no
summary, notes sent to the inbox, links that no longer resolve, and names that collided.

Exit codes: 0 = done (or a dry run), 1 = copied, but the new vault has lint errors,
2 = bad arguments, or the vaults cannot be used (the message says why).
Standard library only.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import io
import os
import re
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))

import vault as kit  # noqa: E402  (the shared vault.py in this folder)

DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-(.+)$")
ADR_RE = re.compile(r"^(ADR-\d+)\b", re.I)
STAGE_RE = re.compile(r"-([1-6])-(roles|tasks|content|ia|flows|brief)$")
LINK = re.compile(r"(!?)\[\[([^\]|#\\]+)(#[^\]|\\]+)?(?:(\\?\|)([^\]]+))?\]\]")
# A Markdown link to a note: [text](path/to/note.md#heading). Images and web links are not matched.
MD_LINK = re.compile(r"(?<!!)\[([^\]\n]+)\]\(([^)\s]+?\.md)(#[^)\s]*)?\)")
# Legacy properties that are carried over, or that the new place of the note already says.
CARRIED_KEYS = {
    "tags", "status", "umbrella", "related_design", "promoted_to", "owners", "stage", "stage_name",
    "current_stage", "primary_role", "approved_by", "approved_on",
}
HEADER_FIELDS = re.compile(r"^\*\*(Status|Date|Authors|Project|Owners):\*\*.*\n", re.M)
SKIP_FOLDERS = {".obsidian", ".trash", ".git", "Templates", "Index"}
COMPANIONS = {"_discussions": "log", "_snippets": "snippets", "_ux": "ux-companion"}
UX_GUIDES = {"ux flow reference", "ux flow process guide"}
STAGE_TITLES = {1: "Roles & personas", 2: "Goals & tasks", 3: "Content inventory", 4: "Information architecture", 5: "User flows", 6: "Design brief"}
STATUS_MAP = {
    "draft": "draft", "in review": "proposed", "in-review": "proposed", "proposed": "proposed",
    "accepted": "accepted", "active": "accepted", "implementing": "accepted",
    "implemented": "done", "done": "done", "promoted": "done",
    "abandoned": "dropped", "rejected": "dropped", "deprecated": "dropped",
    "superseded": "superseded", "deferred": "parked", "parked": "parked",
    "candidate": "proposed", "adopted": "accepted", "retired": "dropped",
}


class UpgradeError(Exception):
    """The upgrade cannot run; the message says why."""


@dataclass
class Source:
    """One legacy note, and where it goes."""

    path: Path
    rel: str  # posix path below the legacy vault, with .md
    fm: dict
    body: str
    kind: str = ""  # design, part, log, snippets, ux-companion, adr, ux-hub, ux-stage, principles, inbox, project, skip
    slug: str = ""  # its own slug (no date)
    design: str = ""  # the slug of the design folder it lands in
    name: str = ""  # the new note name
    target: str = ""  # posix path below the new vault
    created: str = ""
    review: bool = False  # sent to the inbox because nothing else fits
    owner: Source | None = None  # the design hub a part or a companion belongs to

    @property
    def stem(self) -> str:
        return self.path.stem


@dataclass
class Report:
    copied: list[tuple[str, str]] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    not_copied: list[str] = field(default_factory=list)
    inbox: list[str] = field(default_factory=list)
    no_summary: list[tuple[str, str]] = field(default_factory=list)  # (status, target)
    unresolved: list[tuple[str, str]] = field(default_factory=list)
    collisions: list[str] = field(default_factory=list)
    unknown_status: list[tuple[str, str]] = field(default_factory=list)
    dropped_tags: dict[str, int] = field(default_factory=dict)
    dropped_keys: dict[str, int] = field(default_factory=dict)
    merged: list[str] = field(default_factory=list)  # extra review logs folded into a design's one log
    generated: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- small helpers
def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def split_date(stem: str) -> tuple[str, str]:
    """('2026-10-01', 'export-design') for a dated name, else ('', stem)."""
    m = DATE_RE.match(stem)
    return (m.group(1), m.group(2)) if m else ("", stem)


def quoted(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', "'") + '"'


def link_stem(value) -> str:
    """The note name a frontmatter link points at: the last path segment, no anchor."""
    targets = kit.link_targets(value)
    return targets[0].split("/")[-1].strip() if targets else ""


def split_sections(body: str) -> tuple[str, list[tuple[str, str]]]:
    """(the text before the first ``## `` heading, [(title, text including its heading)])."""
    head: list[str] = []
    out: list[tuple[str, list[str]]] = []
    in_fence = False
    for line in body.split("\n"):
        if line.strip().startswith(("```", "~~~")):
            in_fence = not in_fence
        if not in_fence and line.startswith("## "):
            out.append((line[3:].strip(), [line]))
        elif out:
            out[-1][1].append(line)
        else:
            head.append(line)
    return "\n".join(head), [(title, "\n".join(lines)) for title, lines in out]


def take_section(body: str, title: str) -> tuple[str, str]:
    """(body without the section, the section's text without its heading)."""
    head, secs = split_sections(body)
    kept, taken = [], ""
    for name, text in secs:
        if name.strip().lower() == title.lower() and not taken:
            taken = text.split("\n", 1)[1].strip() if "\n" in text else ""
        else:
            kept.append(text)
    rest = "\n".join([head] + kept) if kept else head
    return re.sub(r"\n(?:---\s*\n+)+\Z", "\n", rest.rstrip() + "\n"), taken


def legacy_status(src: Source, report: Report, default: str = "draft") -> str:
    """The v2 status for a legacy note, from its property, its ``**Status:**`` line, or its tag."""
    found = ""
    prop = src.fm.get("status")
    if isinstance(prop, str) and prop.strip():
        found = prop
    if not found:
        m = re.search(r"^\*\*(?:Principle status|Status):\*\*\s*(.+?)\s*$", src.body, re.M)
        if m and "|" not in m.group(1):
            found = m.group(1)
    if not found:
        found = next((t.split("/", 1)[1] for t in kit.as_list(src.fm.get("tags")) if t.startswith("status/")), "")
    if not found:
        return default
    key = found.strip().lower()
    key = "superseded" if key.startswith("superseded") else key
    if key in STATUS_MAP:
        return STATUS_MAP[key]
    report.unknown_status.append((src.rel, found.strip()))
    return default


def header_value(body: str, name: str) -> str:
    m = re.search(rf"^\*\*{name}:\*\*\s*(.+?)\s*$", body, re.M)
    value = m.group(1).strip() if m else ""
    return "" if "|" in value or value.startswith("[") or value.upper().startswith("YYYY") else value


def frontmatter(pairs: list[tuple[str, object]]) -> str:
    lines = []
    for key, value in pairs:
        if isinstance(value, list):
            if not value:
                lines.append(f"{key}: []")
            else:
                lines.append(f"{key}:")
                lines += [f'  - "[[{v}]]"' for v in value]
        else:
            lines.append(f"{key}: {value}")
    return "---\n" + "\n".join(lines) + "\n---\n\n"


# ----------------------------------------------------------------------- planning
def read_sources(legacy: Path, report: Report) -> list[Source]:
    sources = []
    skipped: dict[str, int] = {}
    for path in sorted(legacy.rglob("*")):
        parts = path.relative_to(legacy).parts
        if not path.is_file():
            continue
        if SKIP_FOLDERS & set(parts[:-1]):
            top = next(p for p in parts if p in SKIP_FOLDERS)
            if top in ("Templates", "Index"):
                skipped[f"{top}/"] = skipped.get(f"{top}/", 0) + 1
            continue
        if path.suffix.lower() != ".md":
            if path.suffix.lower() == ".base":
                report.not_copied.append(f"{'/'.join(parts)} (the views in 90-views/ replace it)")
            else:
                report.not_copied.append(f"{'/'.join(parts)} (not a note; copy it by hand if it is needed)")
            continue
        text = path.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
        fm, body = kit.parse_frontmatter(text)
        sources.append(Source(path, "/".join(parts), fm, body))
    for folder, count in sorted(skipped.items()):
        why = "the plugin's templates replace them" if folder == "Templates/" else "the views in 90-views/ replace them"
        report.not_copied.append(f"{folder} ({count} file(s); {why})")
    return sources


def classify(src: Source, report: Report) -> None:
    parts = src.rel.split("/")
    tags = kit.as_list(src.fm.get("tags"))
    src.created, src.slug = split_date(src.stem)
    src.slug = slugify(src.slug)
    top = parts[0]
    if top == "Designs" and len(parts) >= 3 and parts[1] in COMPANIONS:
        src.kind = COMPANIONS[parts[1]]
    elif top in ("Designs", "Deferred"):
        src.kind = "design"
    elif top == "ADRs" and ADR_RE.match(src.stem):
        src.kind = "adr"
    elif top == "UX" and len(parts) == 2:
        if "type/ux-principles" in tags or src.stem.lower() == "ux principles":
            src.kind = "principles"
        elif src.stem.lower() in UX_GUIDES:
            src.kind = "skip"
            report.not_copied.append(f"{src.rel} (the ux-flow skill replaces it)")
        else:
            src.kind, src.review = "inbox", True
    elif top == "UX" and len(parts) == 3:
        folder = parts[1]
        if src.stem == folder:
            src.kind = "ux-hub"
        elif src.stem.startswith(folder + "-") and STAGE_RE.search(src.stem):
            src.kind = "ux-stage"
        else:
            src.kind, src.review = "inbox", True
        src.design = slugify(split_date(folder)[1])
    elif top == "+":
        src.kind = "inbox"
    elif len(parts) == 1 and "type/project" in tags:
        src.kind = "project"
    elif len(parts) == 1 and src.stem.lower() in ("readme", "claude", "home"):
        src.kind = "skip"
        report.not_copied.append(f"{src.rel} (the new vault has its own)")
    else:
        src.kind, src.review = "inbox", True


def is_archived(src: Source) -> bool:
    return "_archive" in src.rel.split("/")


def find_owners(sources: list[Source]) -> list[Source]:
    """Decide which design each part and companion belongs to. Returns the design hubs."""
    designs = {s.stem: s for s in sources if s.kind == "design"}
    # A design whose "umbrella" is another design becomes a part of it.
    for src in list(designs.values()):
        hub = designs.get(link_stem(src.fm.get("umbrella")))
        if hub is not None and hub is not src:
            src.kind, src.owner = "part", hub
    hubs = [s for s in designs.values() if s.kind == "design"]
    by_slug: dict[str, list[Source]] = {}
    for hub in hubs:
        by_slug.setdefault(hub.slug, []).append(hub)

    # A companion belongs to the design its related_design names, or the one its own name matches.
    for src in (s for s in sources if s.kind in COMPANIONS.values()):
        owner = designs.get(link_stem(src.fm.get("related_design"))) or designs.get(src.stem)
        same_slug = by_slug.get(re.sub(r"-(review-log|snippets|discussion|ux)$", "", src.slug), [])
        if owner is None and len(same_slug) == 1:  # two designs with one slug: do not guess
            owner = same_slug[0]
        if owner is None:
            src.kind, src.review = "inbox", True
        else:
            src.owner = owner.owner or owner  # a part's companion goes with the part's hub
    return hubs


def plan(sources: list[Source], report: Report, only: set[str] | None) -> list[Source]:
    """Give every source its kind, design folder, new name, and target path."""
    for src in sources:
        classify(src, report)
    hubs = find_owners(sources)
    taken: dict[str, Source] = {}

    def claim(src: Source, wanted: str) -> str:
        name, n = wanted, 1
        while name.lower() in taken:
            n += 1
            name = f"{wanted}-{n}"
        if name != wanted:
            report.collisions.append(f"{src.rel} -> {name} ({wanted} was taken by {taken[wanted.lower()].rel})")
        taken[name.lower()] = src
        return name

    # 1. Design hubs claim their names first. An active design gets the plain slug; an
    #    archived one with the same slug gets the number.
    for src in sorted(hubs, key=lambda s: (is_archived(s), s.rel)):
        src.name = src.design = claim(src, src.slug)
        src.target = f"50-designs/{src.name}/{src.name}.md"
    # 2. Only now do parts and companions learn their folder: the name their owner really got.
    for src in (s for s in sources if s.owner is not None):
        src.design = src.owner.name
    if only:
        for src in (s for s in sources if s.kind != "skip" and s.design not in only):
            src.kind, src.name, src.target = "skip", "", ""

    order = {"adr": 1, "part": 2, "ux-hub": 3, "ux-stage": 4, "project": 5}
    for src in sorted((s for s in sources if s.kind not in ("design", "skip")), key=lambda s: (order.get(s.kind, 9), s.rel)):
        d = src.design
        if src.kind == "part":
            own = src.slug[len(src.owner.slug) + 1:] if src.slug.startswith(src.owner.slug + "-") else src.slug
            src.name = claim(src, f"{d}.{own or src.slug}")
            src.target = f"50-designs/{d}/{src.name}.md"
        elif src.kind == "log":
            # Every review log of a design goes into that design's one log, so they share a name.
            src.name = f"{d}.log"
            taken.setdefault(src.name.lower(), src)
            src.target = f"50-designs/{d}/{src.name}.md"
        elif src.kind in COMPANIONS.values():
            src.name = claim(src, f"{d}.{src.kind}")
            src.target = f"50-designs/{d}/{src.name}.md"
        elif src.kind == "adr":
            src.name = claim(src, src.stem)
            src.target = f"60-decisions/{src.name}.md"
        elif src.kind == "ux-hub":
            src.name = claim(src, f"{d}.ux")
            src.target = f"50-designs/{d}/{src.name}.md"
        elif src.kind == "ux-stage":
            m = STAGE_RE.search(src.stem)
            src.name = claim(src, f"{d}.ux-{m.group(1)}-{m.group(2)}")
            src.target = f"50-designs/{d}/{src.name}.md"
        elif src.kind == "project":
            src.name = claim(src, src.slug)
            src.target = f"10-project/{src.name}.md"
        elif src.kind == "inbox":
            src.name = claim(src, src.slug or "note")
            src.target = f"00-inbox/{src.name}.md"
        elif src.kind == "principles":
            src.name = claim(src, "ux-principles-legacy")
            src.target = f"00-inbox/{src.name}.md"
    return sources


# ------------------------------------------------------------------------- links
class Names:
    """Resolve a legacy link target to a new note name."""

    def __init__(self, sources: list[Source], principles: dict[str, str]):
        self.by_stem: dict[str, Source] = {}
        self.companion: dict[tuple[str, str], Source] = {}
        for s in sources:
            if not s.name:
                continue
            if s.kind in COMPANIONS.values():
                folder = next(k for k, v in COMPANIONS.items() if v == s.kind)
                self.companion[(folder, s.stem.lower())] = s
            else:
                self.by_stem.setdefault(s.stem.lower(), s)
        self.principles = principles  # "p1" -> new note name
        self.new_names = {s.name.lower() for s in sources if s.name} | set(principles.values())

    def resolve(self, target: str, anchor: str) -> tuple[str, bool] | None:
        """(new target, keep the anchor and alias) or ``None`` when the link is not ours."""
        segments = [p for p in target.replace("\\", "/").split("/") if p and p != ".." and not p.startswith("$")]
        if not segments:
            return None
        stem = segments[-1].removesuffix(".md")
        low = stem.lower()
        if low == "ux principles":
            pid = anchor.lstrip("#").strip().lower()
            if pid in self.principles:
                return self.principles[pid], False
        for folder in COMPANIONS:
            if folder in segments[:-1] and (folder, low) in self.companion:
                return self.companion[(folder, low)].name, True
        if low in self.by_stem:
            return self.by_stem[low].name, True
        return None


def rewrite_links(text: str, names: Names, src: Source, report: Report) -> str:
    def one(m: re.Match) -> str:
        bang, target, anchor, bar, alias = m.group(1), m.group(2).strip(), m.group(3) or "", m.group(4) or "", m.group(5) or ""
        low = target.split("/")[-1].lower()
        if low == "ux flow status.base":
            return "![[90-views/ux-flow.base#This feature]]"
        if low in UX_GUIDES:
            return target.split("/")[-1]
        found = names.resolve(target, anchor)
        if found is None:
            if low.removesuffix(".md") not in names.new_names:
                report.unresolved.append((src.target, m.group(0)))
            return m.group(0)
        name, keep = found
        return f"{bang}[[{name}{anchor}{bar}{alias}]]" if keep else f"{bang}[[{name}]]"

    def markdown(m: re.Match, in_table: bool) -> str:
        label, target, anchor = m.group(1), unquote(m.group(2)), unquote(m.group(3) or "")
        if "://" in target:
            return m.group(0)
        found = names.resolve(target, anchor)
        if found is None:
            report.unresolved.append((src.target, m.group(0)))
            return m.group(0)
        name, keep = found
        bar = "\\|" if in_table else "|"  # a pipe inside a table cell must be escaped
        return f"[[{name}{anchor if keep else ''}{bar}{label}]]"

    out, in_fence = [], False
    for line in text.split("\n"):
        if line.strip().startswith(("```", "~~~")):
            in_fence = not in_fence
        if in_fence:
            out.append(line)
            continue
        in_table = line.lstrip().startswith("|")
        out.append(MD_LINK.sub(lambda m: markdown(m, in_table), LINK.sub(one, line)))
    return "\n".join(out)


# ------------------------------------------------------------------- conversion
def note_leftovers(src: Source, report: Report) -> None:
    """Count the legacy tags and properties that have no place in a v2 note."""
    for tag in kit.as_list(src.fm.get("tags")):
        if not tag.startswith(("status/", "type/")):
            report.dropped_tags[tag] = report.dropped_tags.get(tag, 0) + 1
    for key in src.fm:
        if key not in CARRIED_KEYS and not key.startswith("_"):
            report.dropped_keys[key] = report.dropped_keys.get(key, 0) + 1


def clean_body(body: str) -> str:
    body = HEADER_FIELDS.sub("", body)
    body = re.sub(r"\n{3,}", "\n\n", body).strip() + "\n"
    # The rule that closed the legacy header block has nothing above it now.
    return re.sub(r"\A(# [^\n]*\n)\n---[ \t]*\n", r"\1", body)


def convert_design(src: Source, sources: list[Source], names: Names, report: Report, today: str) -> dict[str, str]:
    """A legacy design document: the hub (or part), plus a plan part and a log."""
    out: dict[str, str] = {}
    is_part = src.kind == "part"
    folder = src.design
    status = legacy_status(src, report)
    if src.rel.startswith("Deferred/") or "/Deferred/" in src.rel:
        status = "parked"
    owner = header_value(src.body, "Authors")
    created = src.created or header_value(src.body, "Date") or today
    body, history = take_section(src.body, "Status History")
    body, plan_text = take_section(body, "Implementation Plan")
    body = clean_body(body)

    related = [n for n in (names.resolve(link_stem(src.fm.get(k)), "") for k in ("related_design",)) if n]
    decided = [n for n in (names.resolve(link_stem(src.fm.get(k)), "") for k in ("promoted_to",)) if n]
    pairs: list[tuple[str, object]] = [("type", "part" if is_part else "design"), ("status", status), ("summary", "")]
    if is_part:
        pairs.append(("parent", f'"[[{folder}]]"'))
    pairs += [("owner", quoted(owner) if owner else ""), ("created", created), ("tags", "[]")]
    pairs += [("depends_on", []), ("implements", []), ("decided_by", [n for n, _ in decided])]
    if not is_part:
        pairs.append(("related", [n for n, _ in related]))
    pairs += [("ado", "[]"), ("legacy", "true")]

    if not is_part:
        members = sorted(
            (s for s in sources if s.design == folder and s is not src and s.kind in ("part", "snippets", "ux-companion", "ux-hub")),
            key=lambda s: s.name,
        )
        rows = [f"| [[{s.name}]] | {'UX flow' if s.kind == 'ux-hub' else 'Copied from ' + s.rel} |" for s in members]
        if plan_text:
            rows.append(f"| [[{folder}.plan]] | The implementation plan, moved out of the design as written |")
        if rows:
            body += "\n## Parts\n\n| Part | Summary |\n|---|---|\n" + "\n".join(rows) + "\n"
        body += f"\n## Log\n[[{folder}.log]]\n"
    out[src.target] = frontmatter(pairs) + rewrite_links(body, names, src, report)

    if plan_text:
        plan_name = f"{src.name}.plan" if not is_part else f"{src.name}-plan"
        plan_pairs: list[tuple[str, object]] = [
            ("type", "part"), ("status", status), ("summary", ""), ("parent", f'"[[{folder}]]"'), ("created", created),
            ("tags", "[]"), ("depends_on", [src.name]), ("implements", []), ("ado", "[]"), ("legacy", "true"),
        ]
        plan_body = (
            f"# Plan: {src.name}\n\n## TL;DR\n- A legacy implementation plan, moved out of the design as it was written.\n"
            "- It is not yet in the feature and task format.\n\n## Legacy implementation plan\n\n" + plan_text.strip() + "\n"
        )
        target = f"50-designs/{folder}/{plan_name}.md"
        out[target] = frontmatter(plan_pairs) + rewrite_links(plan_body, names, src, report)
        report.generated.append(f"{target} (from the Implementation Plan section of {src.rel})")
    if history:
        src.fm["_history"] = history
    return out


def convert_log(folder: str, design: Source | None, companions: list[Source], histories: list[tuple[Source, str]],
                names: Names, report: Report, today: str) -> str:
    """The design's log: one v2 row, then the legacy history and every review log as they were written."""
    origin = design.rel if design else (companions[0].rel if companions else "the legacy vault")
    text = frontmatter([("type", "log"), ("parent", f'"[[{folder}]]"'), ("legacy", "true")])
    text += (
        f"# Log: {folder}\n\nOne line per decision or change. No verbatim old text.\n\n"
        "| ID | Date | Change | Why | Who |\n|---|---|---|---|---|\n"
        f"| R01 | {today} | Copied from the legacy vault (`{origin}`) | Upgrade to vault schema v2 | vault_upgrade.py |\n"
    )
    for owner, table in histories:
        text += f"\n## Legacy status history: {owner.name}\n\n{rewrite_links(table.strip(), names, owner, report)}\n"
    for companion in companions:
        body = re.sub(r"^# .*\n", "", companion.body.strip() + "\n", count=1).strip()
        title = "Legacy review log" if len(companions) == 1 else f"Legacy review log: {companion.stem}"
        text += f"\n## {title}\n\n" + rewrite_links(body, names, design or companion, report) + "\n"
    return text


def convert_companion(src: Source, names: Names, report: Report, today: str) -> str:
    label = "Code snippets" if src.kind == "snippets" else "UX companion"
    pairs: list[tuple[str, object]] = [
        ("type", "part"), ("status", legacy_status(src, report, "accepted")), ("summary", quoted(f"{label} for the {src.design} design, copied from the legacy vault.")),
        ("parent", f'"[[{src.design}]]"'), ("created", src.created or today), ("tags", "[]"), ("legacy", "true"),
    ]
    return frontmatter(pairs) + rewrite_links(clean_body(src.body), names, src, report)


def convert_adr(src: Source, supersedes: list[str], names: Names, report: Report, today: str) -> str:
    pairs: list[tuple[str, object]] = [
        ("type", "decision"), ("id", ADR_RE.match(src.stem).group(1).upper()), ("status", legacy_status(src, report, "proposed")),
        ("summary", ""), ("owner", ""), ("created", header_value(src.body, "Date") or today), ("tags", "[]"),
        ("depends_on", []), ("supersedes", supersedes), ("related", []), ("legacy", "true"),
    ]
    return frontmatter(pairs) + rewrite_links(clean_body(src.body), names, src, report)


def convert_ux(src: Source, sources: list[Source], names: Names, report: Report, today: str) -> str:
    folder = src.design
    created = split_date(src.rel.split("/")[1])[0] or today
    status = legacy_status(src, report)
    body, history = take_section(src.body, "Status History")
    if history:
        src.fm["_history"] = history
    body = HEADER_FIELDS.sub("", body)
    body = body.replace(" How the process works is in [[UX Flow Process Guide]].", "")
    body = body.replace("## Review this\n", "## TL;DR\n")
    title = re.search(r"^# .*?:\s*(.+)$", body, re.M)
    feature = title.group(1).strip() if title else folder

    def text_of(key: str) -> str:
        value = src.fm.get(key)
        return " ".join(value) if isinstance(value, list) else str(value or "")

    if src.kind == "ux-hub":
        existing = {s.name for s in sources if s.design == folder and s.kind == "ux-stage"}
        body = body.replace(
            "| # | Stage | Note | Status | Approved by | Approved on |\n|---|---|---|---|---|---|\n", "| # | Stage | Note |\n|---|---|---|\n"
        )

        def row(m: re.Match) -> str:
            stage = STAGE_RE.search(m.group(3).strip())
            name = f"{folder}.ux-{stage.group(1)}-{stage.group(2)}" if stage else m.group(3).strip()
            return f"| {m.group(1)} | {m.group(2)} | {'[[' + name + ']]' if name in existing else '`' + name + '`'} |"

        body = re.sub(r"^\| (\d) \| ([^|]+?) \| \[\[([^\]]+)\]\] \|[^|\n]*\|[^|\n]*\|[^|\n]*\|$", row, body, flags=re.M)
        body = re.sub(r'^"Not started" means.*\n\n?', "", body, flags=re.M)
        related = names.resolve(link_stem(src.fm.get("related_design")), "")
        pairs: list[tuple[str, object]] = [
            ("type", "part"), ("status", status),
            ("summary", quoted(f"UX flow for {feature}: six stage notes, each approved before the next one starts.")),
            ("parent", f'"[[{folder}]]"'), ("created", created), ("tags", "[]"),
            ("related", [related[0]] if related else []),
            ("current_stage", text_of("current_stage") or "1"), ("primary_role", quoted(text_of("primary_role"))), ("legacy", "true"),
        ]
    else:
        n = int(text_of("stage") or STAGE_RE.search(src.stem).group(1))
        before = f"{folder}.ux" if n == 1 else f"{folder}.ux-{n - 1}-{['', 'roles', 'tasks', 'content', 'ia', 'flows'][n - 1]}"
        have = {s.name for s in sources if s.name}
        cited = sorted({names.principles[p.lower()] for p in re.findall(r"\[\[UX Principles#(P\d+)", body) if p.lower() in names.principles})
        pairs = [
            ("type", "part"), ("status", status),
            ("summary", quoted(f"Stage {n} of the {feature} UX flow: {(text_of('stage_name') or STAGE_TITLES[n]).lower()}.")),
            ("parent", f'"[[{folder}]]"'), ("created", created), ("tags", "[]"),
            ("depends_on", [before] if before in have else []), ("implements", cited),
            ("stage", str(n)), ("stage_name", text_of("stage_name") or STAGE_TITLES[n]),
            ("primary_role", quoted(text_of("primary_role"))), ("approved_by", quoted(text_of("approved_by"))),
            ("approved_on", quoted(text_of("approved_on"))), ("legacy", "true"),
        ]
    body = re.sub(r"\n{3,}", "\n\n", body).strip() + "\n"
    return frontmatter(pairs) + rewrite_links(body, names, src, report)


def principle_notes(src: Source, taken: set[str]) -> tuple[dict[str, str], dict[str, dict]]:
    """('p1' -> new note name, new name -> its fields) for each ``## P#`` section."""
    ids: dict[str, str] = {}
    notes: dict[str, dict] = {}
    _, secs = split_sections(src.body)
    for title, text in secs:
        if not re.fullmatch(r"P\d+", title.strip()):
            continue
        fields = {m.group(1).strip().lower(): m.group(2).strip() for m in re.finditer(r"^\*\*([^*]+?):\*\*[ \t]*(.*)$", text, re.M)}
        topic = fields.get("topic", "")
        wanted = slugify(topic) if topic and not topic.startswith("[") else f"ux-principle-{title.strip().lower()}"
        name, n = wanted, 1
        while name in taken:
            n += 1
            name = f"{wanted}-{n}"
        taken.add(name)
        ids[title.strip().lower()] = name
        notes[name] = {"id": title.strip(), **fields}
    return ids, notes


def convert_principle(name: str, fields: dict, src: Source, names: Names, report: Report, today: str) -> str:
    # Links in a principle are rewritten like any copied note's, and an unresolved one is reported under the principle.
    here = replace(src, target=f"40-principles/{name}.md")
    fields = {key: rewrite_links(value, names, here, report) if key != "id" else value for key, value in fields.items()}
    state = fields.get("principle status", "").strip().lower()
    status = STATUS_MAP.get(state, "proposed")
    if state and state not in STATUS_MAP and "|" not in state:
        report.unknown_status.append((f"{src.rel} {fields['id']}", fields["principle status"]))
    topic, over = fields.get("topic", ""), fields.get("over", "")
    summary = f"{topic.rstrip('.')}, over {over[0].lower() + over[1:].rstrip('.')}." if topic and over and not over.startswith("[") else ""
    pairs: list[tuple[str, object]] = [
        ("type", "principle"), ("domain", "ux"), ("status", status), ("summary", quoted(summary) if summary else ""),
        ("owner", ""), ("created", today), ("tags", "[]"), ("related", []), ("legacy", "true"),
    ]
    lines = [f"# {topic or name}", "", f"Copied from the legacy principles note, where it was {fields['id']}.", ""]
    for label, key in (("Rule", "topic"), ("Over", "over"), ("Why", "why it matters to users"), ("Check", "holds when / yields when"),
                       ("Came from", "came from"), ("Example", "example")):
        if fields.get(key):
            lines += [f"**{label}:** {fields[key]}", ""]
    return frontmatter(pairs) + "\n".join(lines).rstrip() + "\n"


def convert_simple(src: Source, names: Names, report: Report, today: str) -> str:
    if src.kind == "project":
        pairs: list[tuple[str, object]] = [
            ("type", "project"), ("status", legacy_status(src, report, "accepted")), ("summary", ""), ("owner", ""),
            ("created", today), ("tags", "[]"), ("legacy", "true"),
        ]
    else:
        pairs = [("type", "inbox"), ("created", src.created or today), ("legacy", "true")]
    body = src.body if src.kind == "inbox" else clean_body(src.body)
    return frontmatter(pairs) + rewrite_links(body.strip() + "\n", names, src, report)


def ux_stub(folder: str, today: str) -> str:
    """A draft design hub for a UX flow whose design was never written in the legacy vault."""
    pairs: list[tuple[str, object]] = [
        ("type", "design"), ("status", "draft"),
        ("summary", quoted(f"{folder}: only the UX flow exists so far; the design is not written yet.")),
        ("owner", ""), ("created", today), ("tags", "[]"), ("depends_on", []), ("implements", []), ("decided_by", []),
        ("related", []), ("ado", "[]"), ("legacy", "true"),
    ]
    return frontmatter(pairs) + (
        f"# {folder}\n\n## TL;DR\n- The UX flow was copied from the legacy vault. The design itself is not written yet.\n\n"
        f"## Parts\n\n| Part | Summary |\n|---|---|\n| [[{folder}.ux]] | UX flow |\n\n## Log\n[[{folder}.log]]\n"
    )


def build(sources: list[Source], report: Report, today: str) -> dict[str, tuple[str, str]]:
    """Target path -> (text, the legacy path it came from)."""
    principles_src = next((s for s in sources if s.kind == "principles"), None)
    taken = {s.name for s in sources if s.name}
    ids, pnotes = principle_notes(principles_src, taken) if principles_src else ({}, {})
    names = Names(sources, ids)
    out: dict[str, tuple[str, str]] = {}

    # ADR-0002 "Superseded by ADR-0001" becomes supersedes on ADR-0001.
    adrs = {ADR_RE.match(s.stem).group(1).upper(): s for s in sources if s.kind == "adr"}
    supersedes: dict[str, list[str]] = {}
    for src in adrs.values():
        m = re.search(r"^\*\*Status:\*\*\s*Superseded by\s+(ADR-\d+)", src.body, re.M | re.I)
        if m and m.group(1).upper() in adrs:
            supersedes.setdefault(adrs[m.group(1).upper()].name, []).append(src.name)

    for src in sources:
        if not src.target:
            continue
        note_leftovers(src, report)
        if src.kind in ("design", "part"):
            for target, text in convert_design(src, sources, names, report, today).items():
                out[target] = (text, src.rel)
        elif src.kind in ("snippets", "ux-companion"):
            out[src.target] = (convert_companion(src, names, report, today), src.rel)
        elif src.kind == "adr":
            out[src.target] = (convert_adr(src, sorted(supersedes.get(src.name, [])), names, report, today), src.rel)
        elif src.kind in ("ux-hub", "ux-stage"):
            out[src.target] = (convert_ux(src, sources, names, report, today), src.rel)
        elif src.kind in ("project", "inbox", "principles"):
            kind = src.kind
            src.kind = "inbox" if kind == "principles" else kind
            out[src.target] = (convert_simple(src, names, report, today), src.rel)
            src.kind = kind
            if src.review:
                report.inbox.append(f"{src.rel} -> {src.target}")
            elif kind == "principles":
                report.inbox.append(f"{src.rel} -> {src.target} (kept whole; its principles are also split into 40-principles/)")

    if principles_src:
        for name, fields in pnotes.items():
            target = f"40-principles/{name}.md"
            out[target] = (convert_principle(name, fields, principles_src, names, report, today), principles_src.rel)
            report.generated.append(f"{target} (principle {fields['id']} of {principles_src.rel})")

    # One log per design folder: the legacy review log and every status history go into it.
    folders = sorted({s.design for s in sources if s.target.startswith("50-designs/")})
    for folder in folders:
        members = [s for s in sources if s.design == folder and s.target.startswith("50-designs/")]
        design = next((s for s in members if s.kind == "design"), None)
        companions = sorted((s for s in members if s.kind == "log"), key=lambda s: s.rel)
        histories = [(s, s.fm["_history"]) for s in members if s.fm.get("_history")]
        if design is None:
            target = f"50-designs/{folder}/{folder}.md"
            out[target] = (ux_stub(folder, today), "")
            report.generated.append(f"{target} (a draft design hub, so the copied notes have a parent)")
        origin = companions[0].rel if companions else design.rel if design else ""
        log_target = f"50-designs/{folder}/{folder}.log.md"
        out[log_target] = (convert_log(folder, design, companions, histories, names, report, today), origin)
        report.merged += [f"{s.rel} -> {log_target}" for s in companions[1:]]

    # A link to a note this run creates (a plan, a log, a stub) does resolve.
    made = {Path(rel).stem.lower() for rel in out}

    def still_broken(link: str) -> bool:
        wiki = LINK.match(link)
        return wiki is None or wiki.group(2).strip().split("/")[-1].lower() not in made

    report.unresolved = [(note, link) for note, link in report.unresolved if still_broken(link)]
    return out


# ----------------------------------------------------------------------- running
def same_place(a: Path, b: Path) -> bool:
    """Whether two paths are one folder, also on a file system that ignores letter case."""
    if os.path.normcase(str(a)) == os.path.normcase(str(b)):
        return True
    try:
        return a.exists() and b.exists() and os.path.samefile(a, b)
    except OSError:
        return False


def is_inside(child: Path, parent: Path) -> bool:
    """Whether ``child`` is ``parent`` or below it.

    ``child`` may not exist yet, so each of its parents is compared too: the nearest one
    that exists is the same folder as ``parent`` when ``child`` would land inside it. On
    macOS and Windows ``L1`` and ``l1`` are one folder, which comparing the text misses.
    """
    return any(same_place(candidate, parent) for candidate in (child, *child.parents))


def check_vaults(legacy: Path, target: Path) -> None:
    if not legacy.is_dir():
        raise UpgradeError(f"{legacy} is not a folder")
    if (legacy / "_meta" / "vault.json").is_file():
        raise UpgradeError(f"{legacy} is already a schema v2 vault; there is nothing to upgrade")
    if not any((legacy / name).is_dir() for name in ("Designs", "ADRs", "UX")):
        raise UpgradeError(f"{legacy} has no Designs/, ADRs/, or UX/ folder, so it does not look like a legacy design vault")
    if is_inside(target, legacy) or is_inside(legacy, target):
        raise UpgradeError("the new vault must be a separate folder: not the legacy vault, not inside it, and not around it")
    if target.exists():
        if not target.is_dir():
            raise UpgradeError(f"{target} is not a folder")
        if any(target.iterdir()) and not (target / "_meta" / "vault.json").is_file():
            raise UpgradeError(f"{target} is not empty and is not a schema v2 vault; give an empty or new folder")


def render(report: Report, legacy: Path, target: Path, dry: bool, lint_line: str) -> str:
    out = [f"Upgrade: {legacy} -> {target}" + ("   (dry run: nothing was written)" if dry else ""), ""]
    verb = "Would copy" if dry else "Copied"
    out.append(f"{verb} {len(report.copied)} note(s):")
    out += [f"  {old or '(new)'} -> {new}" for old, new in report.copied]
    if report.merged:
        out.append(f"{'Would fold' if dry else 'Folded'} {len(report.merged)} more review log(s) into a design's log:")
        out += [f"  {line}" for line in report.merged]
    if report.skipped:
        out.append(f"Already in the new vault, left as they are: {len(report.skipped)}")
    if report.not_copied:
        out.append(f"Not copied: {len(report.not_copied)}")
        out += [f"  {line}" for line in report.not_copied[:40]]
        if len(report.not_copied) > 40:
            out.append(f"  ... and {len(report.not_copied) - 40} more")
    out += ["", "Needs a person:"]
    needs = False
    if report.no_summary:
        needs = True
        active = [t for s, t in report.no_summary if s not in kit.CLOSED]
        out.append(f"  No summary yet: {len(report.no_summary)} note(s), {len(active)} of them active. Write the active ones first:")
        out += [f"    {t}" for t in active[:25]]
        if len(active) > 25:
            out.append(f"    ... and {len(active) - 25} more")
    for title, lines in (
        ("Sent to 00-inbox/ for review", report.inbox),
        ("Links that no longer resolve", sorted({f"{note}: {link}" for note, link in report.unresolved})),
        ("Names that collided", report.collisions),
        ("Status not recognized, set to a default", [f"{note}: '{value}'" for note, value in report.unknown_status]),
        ("Tags dropped (a v2 tag is an area from _meta/vault.json)", [f"{tag} ({n})" for tag, n in sorted(report.dropped_tags.items())]),
        ("Properties dropped (schema v2 has no place for them; the legacy vault still has them)",
         [f"{key} ({n} note(s))" for key, n in sorted(report.dropped_keys.items())]),
    ):
        if lines:
            needs = True
            out.append(f"  {title}: {len(lines)}")
            out += [f"    {line}" for line in lines[:40]]
            if len(lines) > 40:
                out.append(f"    ... and {len(lines) - 40} more")
    if not needs:
        out.append("  nothing")
    if lint_line:
        out += ["", f"Lint of the new vault: {lint_line}"]
    return "\n".join(out)


def run(legacy: Path, target: Path, *, dry: bool, only: set[str] | None, project: str | None, today: str,
        assets: str | None = None) -> tuple[int, str]:
    check_vaults(legacy, target)
    report = Report()
    sources = plan(read_sources(legacy, report), report, only)
    files = build(sources, report, today)

    is_vault = (target / "_meta" / "vault.json").is_file()
    if not dry and not is_vault:
        ns = argparse.Namespace(assets=assets, project=project or target.name, repo=None, areas=None)
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            code = kit.cmd_init(target, ns)
        if code != 0:
            raise UpgradeError("could not create the new vault: " + sink.getvalue().strip().splitlines()[-1])

    for rel in sorted(files):
        text, origin = files[rel]
        path = target / rel
        if path.exists():
            report.skipped.append(rel)
            continue
        report.copied.append((origin, rel))
        fm, _ = kit.parse_frontmatter(text)
        if fm.get("type") not in kit.NO_SUMMARY_TYPES and not str(fm.get("summary") or "").strip():
            report.no_summary.append((str(fm.get("status", "")), rel))
        if not dry:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")

    lint_line, code = "", 0
    if not dry:
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            lint_code = kit.cmd_lint(kit.Vault(target), None)
        lines = sink.getvalue().strip().splitlines()
        lint_line = lines[-1] if lines else ""
        errors = [line for line in lines if line.startswith("ERROR")]
        if lint_code != 0:
            lint_line += "\n" + "\n".join(f"  {line}" for line in errors[:20])
            code = 1
    return code, render(report, legacy, target, dry, lint_line)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("legacy", help="the legacy vault folder (read only)")
    parser.add_argument("--to", required=True, help="the new vault folder: empty, not there yet, or a v2 vault from an earlier run")
    parser.add_argument("--dry-run", action="store_true", help="show what would be copied and write nothing")
    parser.add_argument("--only", type=lambda s: {x.strip() for x in s.split(",") if x.strip()},
                        help="copy only these designs (by slug, no date), with their parts, logs, and UX notes")
    parser.add_argument("--project", help="the new vault's project name (default: its folder name)")
    parser.add_argument("--date", help="the date for 'created' and log rows, YYYY-MM-DD (default: today)")
    parser.add_argument("--assets", help="the plugin's assets/vault folder (default: beside this script's plugin)")
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        code, text = run(
            Path(args.legacy).expanduser().resolve(), Path(args.to).expanduser().resolve(),
            dry=args.dry_run, only=args.only, project=args.project,
            today=args.date or dt.date.today().isoformat(), assets=args.assets,
        )
    except (UpgradeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
