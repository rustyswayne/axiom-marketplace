#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Check a UX flow folder for traceability and the cutting rule.

A UX flow is one hub note plus up to six stage notes (frontmatter ``stage: 1``
to ``stage: 6``) in one folder. The notes give their items ID-only headings or
ID table cells and link them with wikilinks:

    R1, R2 ...  roles          (stage 1, ``### R1`` headings)
    T1, T2 ...  tasks          (stage 2, ``### T1`` headings + task tables)
    C1, C2 ...  content items  (stage 3, rows of the ``## Inventory`` table)
    G1 / V1 ... groups / views (stage 4, ``### G1`` / ``### V1`` headings)
    F1, F2 ...  flows          (stage 5, ``## F1`` headings)
    B1, B2 ...  brief elements (stage 6, rows of the Default view / Secondary
                                views tables)
    P1, P2 ...  product principles (``## P1`` headings in the vault's
                                principles note, tag ``type/ux-principles``,
                                found in the feature folder's parent folders,
                                up to the vault root)

Two layouts are checked. In a legacy vault (or with no vault) the folder is one feature:
the hub has the tag ``type/ux-flow-hub``, stage notes end ``-N-{name}``, and principles
are ``## P1`` headings in one note. In a schema v2 vault the folder is a design folder,
``50-designs/{slug}/``: the UX hub is the part ``{slug}.ux``, stage notes are parts named
``{slug}.ux-N-{name}``, status is the lowercase ``status`` property only, and each
principle is its own note in ``40-principles/``, cited by name. The design hub, other
parts, and the log in that folder are not part of the trace.

A link's ID is its alias if the alias looks like an ID (``[[x-3-content#Inventory|C4]]``
is C4), otherwise its heading anchor (``[[x-2-tasks#T1]]`` is T1).

Usage:
    uv run "${CLAUDE_PLUGIN_ROOT}/scripts/trace_check.py" <folder-or-hub.md> [--json]

Exit codes: 0 = no errors (warnings allowed), 1 = errors found, 2 = bad invocation.

The script only reads. It never edits a note: findings are for a person (or
the ux-flow skill) to fix in the note, where the fix can be reviewed.
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import vault as vault_kit  # noqa: E402  (the shared vault.py in this folder: it reads the schema file)

ID_RE = re.compile(r"^([RTCGVFBP])(\d+)$")
# "[stage 3] C1 links to T99, which stage 2 doesn't define" -> ("3", "T99")
UNDEFINED_RE = re.compile(r"^\[stage (\d)\] .*?\b([RTCGVF]\d+), which stage \d doesn't define")
LINK_RE = re.compile(r"\[\[([^\]|#\\]+)?(?:#([^\]|\\]+))?(?:\\?\|([^\]]+))?\]\]")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
FIELD_RE = re.compile(r"^\*\*([^*]+?):\*\*\s*(.*?)\s*$")
BARE_ID_RE = re.compile(r"\b([RTCGVFBP]\d+)\b")
CONF_RE = re.compile(r"\*Confidence:\*\s*(High|Medium|Low)", re.I)
CHANGES = ("new", "changed", "existing")

STAGES = {1: "roles", 2: "tasks", 3: "content", 4: "ia", 5: "flows", 6: "brief"}
STAGE_NAMES = "roles|tasks|content|ia|flows|brief"
V1_SUFFIX = re.compile(rf"-[1-6]-({STAGE_NAMES})$")
V2_SUFFIX = re.compile(rf"\.ux-[1-6]-({STAGE_NAMES})$")
# Schema v2: lowercase, in the status property only. The lists come from _meta/schema.json.
V2_STATUSES = set(vault_kit.TYPE_STATUSES["design"])  # stage notes are parts of a design
V2_GATE_OPEN = vault_kit.GATE_OPEN
V2_RETIRED = vault_kit.INACTIVE
V2_PLACEHOLDERS = ("{slug}", "design-slug", "principle-name")
DATED_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")
REQUIRED_SECTIONS = ["Interview", "Removed / deferred", "Assumptions & open questions"]
FREQ_HIGH = ("many times a day", "daily", "weekly")


@dataclass
class Note:
    path: Path
    fm: dict
    lines: list[str]
    stage: int | None

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    summary: dict = field(default_factory=dict)

    def err(self, stage, msg):
        self.errors.append(f"[stage {stage}] {msg}" if stage else msg)

    def warn(self, stage, msg):
        self.warnings.append(f"[stage {stage}] {msg}" if stage else msg)


# ---------- parsing ----------

def unquote(value: str) -> str:
    return value.strip().strip('"').strip("'")


def parse_value(val: str) -> str | list[str]:
    """A scalar, or an inline list ``[a, b]``. A blank value is ``""``, never a list."""
    if val.startswith("[") and val.endswith("]"):
        return [unquote(v) for v in val[1:-1].split(",") if v.strip()]
    return unquote(val)


def parse_frontmatter(lines: list[str]) -> tuple[dict, int]:
    """A deliberately small YAML subset: ``key: value``, ``key: [a, b]`` and ``- item`` lists."""
    if not lines or lines[0].strip() != "---":
        return {}, 0
    fm: dict = {}
    key = None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return fm, i + 1
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if m:
            key = m.group(1)
            fm[key] = parse_value(m.group(2).strip())
        elif key and line.strip().startswith("- "):
            if not isinstance(fm.get(key), list):
                fm[key] = []
            fm[key].append(unquote(line.strip()[2:]))
    # Never closed: this is not frontmatter (a leading thematic break, a lost fence),
    # so the body must not be read as YAML.
    return {}, 0


def fm_list(fm: dict, key: str) -> list[str]:
    """A frontmatter value as a list: ``tags: a`` and ``tags: [a]`` both give ``["a"]``."""
    val = fm.get(key)
    if isinstance(val, list):
        return val
    return [val] if val else []


def fm_str(fm: dict, key: str) -> str:
    """A scalar frontmatter value: ``""`` for a blank, ``[]`` or missing key; lists are joined."""
    val = fm.get(key)
    if isinstance(val, list):
        return ", ".join(v for v in val if v).strip()
    return str(val or "").strip()


def load(path: Path) -> Note:
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()  # -sig: a BOM must not hide the properties
    fm, _ = parse_frontmatter(lines)
    stage = None
    try:
        stage = int(str(fm.get("stage", "")).strip())
    except ValueError:
        pass
    return Note(path, fm, lines, stage)


CODE_RE = re.compile(r"`[^`\n]*`")
# A single-bracket placeholder such as "[the two or three tasks ..., e.g. T1, T2]".
# Wikilinks (double brackets) are not placeholders.
PLACEHOLDER_RE = re.compile(r"(?<!\[)\[(?!\[)[^\[\]]*\](?!\])")


def strip_code(text: str) -> str:
    """``text`` without fenced blocks and `inline code`: links in either are examples."""
    kept, in_fence = [], False
    for line in text.split("\n"):
        if line.strip().startswith(("```", "~~~")):
            in_fence = not in_fence
        elif not in_fence:
            kept.append(line)
    return CODE_RE.sub("", "\n".join(kept))


def link_ids(text: str) -> list[str]:
    """IDs of the wikilinks in ``text``; links in code (inline or fenced) are examples, not links."""
    out = []
    for target, anchor, alias in LINK_RE.findall(strip_code(text)):
        if target.strip().endswith(".log"):
            continue  # a design's log: its rows are R01, R02 ..., which are not roles
        for cand in (alias.strip(), anchor.strip()):
            if ID_RE.match(cand):
                out.append(cand)
                break
    return out


def link_targets(text: str) -> list[str]:
    return [t.strip() for t, _, _ in LINK_RE.findall(strip_code(text)) if t.strip()]


def sections(note: Note) -> list[tuple[int, str, int, int]]:
    """(level, title, start, end) for every heading, end exclusive."""
    heads = []
    in_fence = False
    for i, line in enumerate(note.lines):
        if line.strip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = HEADING_RE.match(line)
        if m:
            heads.append((len(m.group(1)), m.group(2), i))
    out = []
    for n, (lvl, title, start) in enumerate(heads):
        end = len(note.lines)
        for lvl2, _, start2 in heads[n + 1:]:
            if lvl2 <= lvl:
                end = start2
                break
        out.append((lvl, title, start, end))
    return out


def section_text(note: Note, title: str) -> str | None:
    for _, t, s, e in sections(note):
        if t.strip().lower() == title.lower():
            return "\n".join(note.lines[s + 1:e])
    return None


def id_sections(note: Note, prefix: str) -> dict[str, str]:
    """``### T1`` style sections whose title is exactly an ID with this prefix."""
    out = {}
    for _, t, s, e in sections(note):
        m = ID_RE.match(t.strip())
        if m and m.group(1) == prefix:
            out[t.strip()] = "\n".join(note.lines[s + 1:e])
    return out


def fields(body: str) -> dict[str, str]:
    out = {}
    for line in body.splitlines():
        m = FIELD_RE.match(line.strip())
        if m:
            out[m.group(1).strip().lower()] = m.group(2).strip()
    return out


def split_row(line: str) -> list[str]:
    # Split on pipes that aren't escaped (``\|`` inside wikilinks in tables).
    cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
    return [c.strip() for c in cells]


def tables(body: str) -> list[list[dict[str, str]]]:
    """Every Markdown table in ``body`` as a list of {header: cell} rows."""
    out, lines, i = [], body.splitlines(), 0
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


def first_id(cell: str) -> str | None:
    ids = link_ids(cell)
    if ids:
        return ids[0]
    m = ID_RE.match(cell.strip().strip("*"))
    return cell.strip().strip("*") if m else None


def status_of(note: Note) -> str:
    return fm_str(note.fm, "status") or "Draft"


def is_vault_root(d: Path) -> bool:
    """The last folder to search: a vault root, a repo root, or the ``ux-flow/`` folder.

    A vault root has ``.obsidian/`` or ``UX/UX Flow Reference.md``; a bare ``UX/`` folder
    (say, ``docs/UX/`` of design assets) is not enough, as in the ux-flow skill. The no-vault layout keeps features in
    ``./ux-flow/``, and the repo root has ``.git``.
    """
    return (
        (d / ".obsidian").is_dir()
        or (d / "UX" / "UX Flow Reference.md").is_file()
        or (d / ".git").exists()
        or d.name == "ux-flow"
    )


def find_principles(folder: Path) -> Note | None:
    """The vault's principles note: tag type/ux-principles, in a parent folder.

    Looks at most three folders up and never above the vault root (or, with no vault,
    the ``ux-flow/`` folder or repo root), so it does not read every note in, say, the
    OneDrive folder that holds the vault or the folder that holds the repo.
    """
    for d in list(folder.parents)[:3]:
        for p in sorted(d.glob("*.md")):
            n = load(p)
            if "type/ux-principles" in fm_list(n.fm, "tags"):
                return n
        if is_vault_root(d):
            break
    return None


def v2_vault_root(folder: Path) -> Path | None:
    """The vault root when ``folder`` is a design folder of a schema v2 vault, else ``None``.

    That is ``{vault}/50-designs/{slug}/`` where the vault has ``_meta/vault.json``. Any
    other folder, also a ``UX/`` folder inside a v2 vault, is checked as the legacy layout.
    """
    root = folder.parent.parent
    if folder.parent.name == "50-designs" and (root / "_meta" / "vault.json").is_file():
        return root
    return None


def v2_role(n: Note, folder: Path, r: Report) -> str:
    """What a note in a v2 design folder is to the trace: ``"hub"``, ``"stage"``, or ``""``.

    A design folder also holds the design hub, other parts, and the log; those are left
    alone. A note that looks like part of the UX flow but is not quite one is reported,
    because the usual cause is a template that was copied where it should have been
    rendered with ``ux_flow_note.py``.
    """
    stem = n.path.stem
    is_part = fm_str(n.fm, "type") == "part"
    if stem == f"{folder.name}.ux":
        if not is_part:
            r.warn(None, f"{n.path.name} is the UX hub but has no 'type: part'; create it with ux_flow_note.py")
        return "hub"
    if n.stage not in STAGES:
        if V2_SUFFIX.search(stem):
            r.warn(None, f"{n.path.name} is named like a stage note but has no 'stage: 1-6' property; not checked")
        return ""
    expected = f"{folder.name}.ux-{n.stage}-{STAGES[n.stage]}"
    if stem != expected:
        r.warn(None, f"{n.path.name} has stage: {n.stage} but is not named {expected}.md; not checked as a stage note")
        return ""
    if status_of(n).lower() in V2_RETIRED:
        return ""
    if not is_part:
        r.err(
            n.stage,
            f"{n.path.name} has no 'type: part': a stage note copied from a template, not created with ux_flow_note.py",
        )
    return "stage"


def principles_v2(root: Path) -> dict[str, str]:
    """Note name (lowercase) -> status, for each ``type: principle`` note in ``40-principles/``."""
    out = {}
    for p in sorted((root / "40-principles").glob("*.md")):
        n = load(p)
        if fm_str(n.fm, "type") == "principle":
            out[p.stem.lower()] = fm_str(n.fm, "status").lower()
    return out


# ---------- checks ----------

def check(folder: Path) -> Report:
    r = Report()
    notes = [load(p) for p in sorted(folder.glob("*.md"))]
    vault_root = v2_vault_root(folder)
    v2 = vault_root is not None
    stage_suffix = V2_SUFFIX if v2 else V1_SUFFIX
    stages: dict[int, Note] = {}
    hub = None
    for n in notes:
        tags = fm_list(n.fm, "tags")
        role = v2_role(n, folder, r) if v2 else ""
        if role == "hub":
            hub = n
        if v2 and role != "stage":
            continue
        if not v2 and n.stage in STAGES and status_of(n).lower() == "superseded":
            continue  # replaced by another note: not part of the trace, and not a duplicate
        if n.stage in STAGES:
            if n.stage in stages:
                r.err(n.stage, f"two notes claim stage {n.stage}: {stages[n.stage].path.name} and {n.path.name}")
            stages[n.stage] = n
        elif "type/ux-flow-hub" in tags:
            hub = n
    if hub is None:
        if v2:
            r.warn(None, f"no UX hub ({folder.name}.ux.md) in this folder")
        else:
            r.warn(None, "no hub note (tag type/ux-flow-hub) in this folder")
    if not stages:
        r.warn(None, "no stage notes yet (frontmatter stage: 1-6); nothing to trace")
        return r

    names = {n.path.stem for n in notes}
    # Stage notes of another feature (a sibling folder) can't be checked from here.
    own_features = {folder.name} if v2 else {stage_suffix.sub("", n.path.stem) for n in stages.values()}
    gate_open = V2_GATE_OPEN if v2 else {"accepted"}

    # Every stage note: required sections, status consistency, links that resolve, gates.
    for s, n in sorted(stages.items()):
        for sec in REQUIRED_SECTIONS:
            if section_text(n, sec) is None:
                r.err(s, f"missing section '## {sec}'")
        st = status_of(n)
        tags = fm_list(n.fm, "tags")
        tag_status = next((t.split("/", 1)[1] for t in tags if t.startswith("status/")), "")
        body_status = re.search(r"^\*\*Status:\*\*\s*(\w+)\s*$", n.text, re.M)
        if v2:
            # Schema v2: status lives in the property only, in lowercase.
            if st not in V2_STATUSES:
                r.err(s, f"status '{st}' is not one of {', '.join(sorted(V2_STATUSES))} (lowercase)")
            if tag_status:
                r.err(s, f"status tag 'status/{tag_status}' found; in a v2 vault status is the property only")
            if re.search(r"^\*\*Status:\*\*", n.text, re.M):
                r.err(s, "'**Status:**' line found; in a v2 vault status is the property only")
            if section_text(n, "Status History") is not None:
                r.warn(s, "'## Status History' section found; in a v2 vault history is a row in the design's log")
        else:
            if tag_status and tag_status.lower() != st.lower():
                r.warn(s, f"status property '{st}' and tag 'status/{tag_status}' disagree")
            if body_status and body_status.group(1).lower() != st.lower():
                r.warn(s, f"status property '{st}' and **Status:** line '{body_status.group(1)}' disagree")
        if st.lower() in gate_open and not fm_str(n.fm, "approved_by"):
            r.err(s, f"{st} with no approved_by" if v2 else "Accepted with no approved_by")
        prev = stages.get(s - 1)
        if s > 1:
            if prev is None:
                r.err(s, f"stage {s} exists but stage {s - 1} doesn't")
            elif status_of(prev).lower() not in gate_open:
                wanted = "accepted" if v2 else "Accepted"
                r.err(s, f"started before its gate: stage {s - 1} is {status_of(prev)}, not {wanted}")
        for t in set(link_targets(n.text)):
            base = t.split("/")[-1]
            if base.startswith("YYYY") or (v2 and any(ph in base for ph in V2_PLACEHOLDERS)):
                r.warn(s, f"template placeholder link left in: [[{t}]]")
            elif v2 and DATED_RE.match(base):
                r.warn(s, f"dated note name in a link: [[{t}]]; a v2 note has no date in its name")
            elif (stage_suffix.search(base) and stage_suffix.sub("", base) in own_features
                  and base not in names):
                r.err(s, f"link to a stage note that doesn't exist: [[{t}]]")

    roles, primary = {}, set()
    tasks, task_role, task_meta = {}, {}, {}
    top_tasks: set[str] = set()
    content: dict[str, dict] = {}
    groups, views, flows = {}, {}, {}

    # Stage 1: exactly one primary role.
    n1 = stages.get(1)
    if n1:
        roles = id_sections(n1, "R")
        for rid, body in roles.items():
            f = fields(body)
            pr = f.get("priority", "").lower()
            if pr.startswith("primary"):
                primary.add(rid)
            elif pr.startswith("secondary"):
                if not f.get("where they're served instead", "").strip():
                    r.warn(1, f"{rid} is secondary but doesn't say where it's served instead")
            else:
                r.err(1, f"{rid} has no **Priority:** Primary or Secondary")
        if len(primary) != 1:
            r.err(1, f"exactly one primary role required, found {len(primary)}: {sorted(primary) or 'none'}")
        if not fm_str(n1.fm, "primary_role"):
            r.warn(1, "frontmatter primary_role is empty")

    # Stage 2: every task links to a role; frequency and criticality from the tables.
    n2 = stages.get(2)
    if n2:
        tasks = id_sections(n2, "T")
        for tid, body in tasks.items():
            rids = [i for i in link_ids(fields(body).get("role", "")) if i.startswith("R")]
            if not rids:
                r.err(2, f"{tid} has no **Role:** link")
                continue
            if roles and rids[0] not in roles:
                r.err(2, f"{tid} links to {rids[0]}, which stage 1 doesn't define")
            task_role[tid] = rids[0]
        for tbl in tables(n2.text):
            for row in tbl:
                tid = first_id(row.get("task", "") or next(iter(row.values()), ""))
                if tid and tid.startswith("T"):
                    task_meta[tid] = (row.get("frequency", "").lower(), row.get("criticality", "").lower())
        for tid in tasks:
            if tid not in task_meta:
                r.warn(2, f"{tid} isn't in any task table (no frequency or criticality)")
            elif not all(task_meta[tid]):
                r.warn(2, f"{tid} is missing frequency or criticality")
        for m in re.finditer(r"^\*\*Top tasks:\*\*\s*(.*)$", n2.text, re.M):
            top_tasks |= set(BARE_ID_RE.findall(PLACEHOLDER_RE.sub("", m.group(1)))) & set(tasks)
        top_tasks = {t for t in top_tasks if task_role.get(t) in primary}
        if primary and not top_tasks:
            r.err(2, "the primary role has no **Top tasks:** line naming its tasks")

    primary_tasks = {t for t, rid in task_role.items() if rid in primary}

    # Stage 3: the cutting rule.
    n3 = stages.get(3)
    if n3:
        inv = section_text(n3, "Inventory")
        if inv is None:
            r.err(3, "missing section '## Inventory'")
            inv = ""
        removed_text = section_text(n3, "Removed / deferred") or ""
        removed_ids = set(BARE_ID_RE.findall(removed_text))
        for tbl in tables(inv):
            for row in tbl:
                cid = first_id(row.get("id", ""))
                if not cid or not cid.startswith("C"):
                    continue
                serves = [i for i in link_ids(row.get("serves", "")) if i.startswith("T")]
                dv = row.get("default view", "").strip()
                low = dv.lower()
                kind = next((k for k in ("visible", "secondary", "removed", "merged") if low.startswith(k)), "")
                merged_into = [i for i in BARE_ID_RE.findall(dv) if i.startswith("C")] if kind == "merged" else []
                content[cid] = {"serves": serves, "kind": kind, "name": row.get("content", ""), "change": "", "into": merged_into}
                if "change" in row:
                    ch = row["change"].strip().lower()
                    if ch in CHANGES:
                        content[cid]["change"] = ch
                    else:
                        r.warn(3, f"{cid} has no Change (New / Changed / Existing)")
                if not kind:
                    r.err(3, f"{cid} has no Default view (Visible / Secondary: … / Merged: C# / Removed)")
                if kind == "merged" and not merged_into:
                    r.err(3, f"{cid} is Merged but doesn't name the item it merged into (Merged: C#)")
                if not serves and kind not in ("removed", "merged"):
                    r.err(3, f"{cid} '{row.get('content', '')}' serves no task but isn't Removed")
                for t in serves:
                    if tasks and t not in tasks:
                        r.err(3, f"{cid} links to {t}, which stage 2 doesn't define")
                if kind == "visible":
                    known = [t for t in serves if not tasks or t in tasks]
                    if known and not (set(known) & primary_tasks):
                        r.err(3, f"{cid} is Visible but serves only secondary-role tasks ({', '.join(known)}); move it to a secondary view")
                    pt = [t for t in serves if t in primary_tasks]
                    if pt and all(task_meta.get(t, ("", ""))[1].startswith("low") and not task_meta.get(t, ("", ""))[0].startswith(FREQ_HIGH) for t in pt):
                        r.warn(3, f"{cid} is Visible but its tasks are all rare and low-criticality")
                if kind in ("secondary", "removed", "merged") and cid not in removed_ids:
                    r.err(3, f"{cid} is {kind} but isn't listed under Removed / deferred with a reason")
        if not content:
            r.err(3, "the Inventory table has no rows with C# IDs")
        for cid, c in content.items():
            for t in c["into"]:
                if t not in content:
                    r.err(3, f"{cid} is merged into {t}, which the Inventory doesn't define")
                elif content[t]["kind"] in ("removed", "merged"):
                    r.err(3, f"{cid} is merged into {t}, which is itself {content[t]['kind']}")
        for t in top_tasks:
            if not any(t in c["serves"] and c["kind"] == "visible" for c in content.values()):
                r.warn(3, f"top task {t} has no Visible content serving it")

    # Stage 4: every Visible item in exactly one default group; nothing Removed placed.
    n4 = stages.get(4)
    if n4:
        groups, views = id_sections(n4, "G"), id_sections(n4, "V")
        placed: dict[str, list[str]] = {}
        for gid, body in {**groups, **views}.items():
            f = fields(body)
            if not f.get("topic"):
                r.warn(4, f"{gid} has no **Topic:**")
            if not [i for i in link_ids(f.get("serves", "")) if i.startswith("T")]:
                r.err(4, f"{gid} serves no task")
            for cid in [i for i in link_ids(f.get("holds", "")) if i.startswith("C")]:
                placed.setdefault(cid, []).append(gid)
                c = content.get(cid)
                if content and c is None:
                    r.err(4, f"{gid} holds {cid}, which stage 3 doesn't define")
                elif c and c["kind"] in ("removed", "merged"):
                    r.err(4, f"{gid} holds {cid}, which stage 3 {c['kind']}; place {', '.join(c['into']) or 'nothing'} instead" if c["kind"] == "merged" else f"{gid} holds {cid}, which stage 3 removed")
                elif c and c["kind"] == "secondary" and gid.startswith("G"):
                    r.err(4, f"{gid} (default view) holds {cid}, which stage 3 moved to a secondary view")
        for cid, c in content.items():
            in_g = [g for g in placed.get(cid, []) if g.startswith("G")]
            if c["kind"] == "visible" and len(in_g) != 1:
                r.err(4, f"{cid} is Visible but sits in {len(in_g)} default-view groups (needs exactly 1)")
            if c["kind"] == "secondary" and not placed.get(cid):
                r.warn(4, f"{cid} moved to a secondary view, but no view holds it")

    # Stage 5: a flow for every primary top task; flows don't use removed content.
    n5 = stages.get(5)
    if n5:
        flows = id_sections(n5, "F")
        covered = set()
        for fid, body in flows.items():
            f = fields(body)
            ts = [i for i in link_ids(f.get("task", "")) if i.startswith("T")]
            if not ts:
                r.err(5, f"{fid} has no **Task:** link")
            covered |= set(ts)
            for t in ts:
                if tasks and t not in tasks:
                    r.err(5, f"{fid} links to {t}, which stage 2 doesn't define")
            for cid in set(i for i in link_ids(body) if i.startswith("C")):
                if content.get(cid, {}).get("kind") in ("removed", "merged"):
                    r.err(5, f"{fid} uses {cid}, which stage 3 {content[cid]['kind']}")
            for gid in set(i for i in link_ids(body) if i[0] in "GV"):
                if n4 and gid not in groups and gid not in views:
                    r.err(5, f"{fid} uses {gid}, which stage 4 doesn't define")
            if "error & empty states" not in body.lower():
                r.err(5, f"{fid} has no **Error & empty states:**")
        for t in sorted(top_tasks - covered):
            r.err(5, f"top task {t} has no flow")

    # Stage 6: every brief element traces C → G/V → T → R; default view only primary + Visible.
    n6 = stages.get(6)
    brief_elems = 0
    if n6:
        for sec, default in (("Default view", True), ("Secondary views", False)):
            body = section_text(n6, sec)
            if body is None:
                r.err(6, f"missing section '## {sec}'")
                continue
            for tbl in tables(body):
                for row in tbl:
                    bid = first_id(row.get("id", ""))
                    if not bid or not bid.startswith("B"):
                        continue
                    brief_elems += 1
                    ids = link_ids(" ".join(row.values()))
                    cs = [i for i in ids if i.startswith("C")]
                    ts = [i for i in ids if i.startswith("T")]
                    gs = [i for i in ids if i[0] in "GV"]
                    rs = [i for i in ids if i.startswith("R")]
                    if not cs:
                        r.err(6, f"{bid} shows no content item (C#)")
                    if not ts:
                        r.err(6, f"{bid} serves no task (T#)")
                    if not gs:
                        r.err(6, f"{bid} isn't placed in a group or view (G#/V#)")
                    if default and not rs:
                        r.err(6, f"{bid} names no role (R#)")
                    for cid in cs:
                        c = content.get(cid)
                        if content and c is None:
                            r.err(6, f"{bid} shows {cid}, which stage 3 doesn't define")
                        elif c and c["kind"] in ("removed", "merged"):
                            r.err(6, f"{bid} shows {cid}, which stage 3 {c['kind']}")
                        elif c and default and c["kind"] != "visible":
                            r.err(6, f"{bid} is in the default view but shows {cid}, which stage 3 moved to a secondary view")
                    if default:
                        for t in ts:
                            if primary_tasks and t not in primary_tasks:
                                r.err(6, f"{bid} is in the default view but serves {t}, a secondary-role task")
                        for rid in rs:
                            if primary and rid not in primary:
                                r.err(6, f"{bid} is in the default view but names {rid}, a secondary role")
                    for g in gs:
                        if n4 and g not in groups and g not in views:
                            r.err(6, f"{bid} names {g}, which stage 4 doesn't define")
        if brief_elems == 0:
            r.err(6, "no brief elements (B# rows) in Default view or Secondary views")

    # Assumptions: each open one says how confident we are.
    conf = {"high": 0, "medium": 0, "low": 0}
    test_first = []
    for s, n in sorted(stages.items()):
        missing = no_impact = 0
        for k, line in enumerate((section_text(n, "Assumptions & open questions") or "").splitlines()):
            if re.match(r"^\s*- \[ \]\s*\*\*Assumption:\*\*", line):
                m = CONF_RE.search(line)
                if m:
                    conf[m.group(1).lower()] += 1
                else:
                    missing += 1
                if "*If wrong:*" not in line:
                    no_impact += 1
                elif m and m.group(1).lower() == "low":
                    test_first.append(s)
        if missing:
            r.warn(s, f"{missing} open assumption(s) with no *Confidence:* High / Medium / Low")
        if no_impact:
            r.warn(s, f"{no_impact} open assumption(s) with no *If wrong:* (what it would change); if it changes nothing, it doesn't belong here")
        if status_of(n).lower() != "draft":
            rv = section_text(n, "Review this")
            if rv is None and v2:
                rv = section_text(n, "TL;DR")  # a v2 stage note carries the review block as its TL;DR
            if rv is None or not re.search(r"\*\*[^*]+:\*\*\s*\S", rv):
                if v2:
                    r.warn(s, "no filled-in '## TL;DR' review block, though the stage is past draft")
                else:
                    r.warn(s, "no filled-in '## Review this' block, though the stage is past Draft")

    # Principles. Legacy: every P# cited must exist in the principles note. Schema v2: each
    # principle is its own note, cited by name; its status says whether the team adopted it.
    pnote = None if v2 else find_principles(folder)
    principles = {}
    if pnote:
        for pid, body in id_sections(pnote, "P").items():
            principles[pid] = fields(body).get("principle status", "").lower()
    cited: dict[str, set] = {}
    for s, n in sorted(stages.items()):
        for pid in set(i for i in link_ids(n.text) if i.startswith("P")):
            cited.setdefault(pid, set()).add(s)
    cited_v2: dict[str, str] = {}
    if v2:
        for pid, ss in sorted(cited.items(), key=lambda x: int(x[0][1:])):
            r.err(
                min(ss),
                f"cites {pid} by number; in a v2 vault cite the principle note by name, for example [[show-less-first]]",
            )
        cited = {}
        known = principles_v2(vault_root)
        for s, n in sorted(stages.items()):
            for name in sorted({t.split("/")[-1].lower() for t in link_targets(n.text)} & set(known)):
                if name in cited_v2:
                    continue
                state = known[name]
                kind = "adopted" if state in V2_GATE_OPEN else "retired" if state in V2_RETIRED else "candidate"
                cited_v2[name] = kind
                if kind == "retired":
                    r.err(s, f"cites the principle [[{name}]], which is {state}")
                elif kind == "candidate":
                    r.warn(
                        s,
                        f"cites the principle [[{name}]], which is {state or 'not accepted'}: a candidate the "
                        "team hasn't adopted; a cut resting on it rests on a draft",
                    )
    for pid, ss in sorted(cited.items(), key=lambda x: int(x[0][1:])):
        first = min(ss)
        if pnote is None:
            r.err(first, f"cites {pid}, but no principles note (tag type/ux-principles) was found above this folder")
        elif pid not in principles:
            r.err(first, f"cites {pid}, which {pnote.path.name} doesn't define")
        elif principles[pid].startswith("retired"):
            r.err(first, f"cites {pid}, which {pnote.path.name} marks Retired")
        elif not principles[pid].startswith("adopted"):
            r.warn(first, f"cites {pid}, a candidate principle the team hasn't adopted; a cut resting on it rests on a draft")

    # Any link, anywhere, to an ID that its defining stage doesn't have.
    defined = {"R": (1, roles), "T": (2, tasks), "C": (3, content), "G": (4, groups), "V": (4, views), "F": (5, flows)}
    reported = {(m.group(1), m.group(2)) for e in r.errors if (m := UNDEFINED_RE.search(e))}
    for s, n in sorted(stages.items()):
        for i in sorted(set(link_ids(n.text))):
            st, items = defined.get(i[0], (None, None))
            if i[0] == "P" or (str(s), i) in reported:
                continue
            if st and st in stages and i not in items and not (s == st and i[0] in "RTGVF"):
                r.err(s, f"links to {i}, which stage {st} doesn't define")
    key = lambda m: int(m[7]) if m.startswith("[stage ") else 0
    r.errors.sort(key=key)
    r.warnings.sort(key=key)
    kinds = [c["kind"] for c in content.values()]
    r.summary = {
        "stages": {s: f"{STAGES[s]}: {status_of(n)}" for s, n in sorted(stages.items())},
        "roles": len(roles), "primary_role": sorted(primary),
        "tasks": len(tasks), "primary_tasks": len(primary_tasks), "top_tasks": sorted(top_tasks, key=lambda x: int(x[1:])),
        "content": {"inventoried": len(content), "visible": kinds.count("visible"), "secondary": kinds.count("secondary"), "removed": kinds.count("removed"), "merged": kinds.count("merged")},
        "groups": len(groups), "secondary_views": len(views), "brief_elements": brief_elems,
        "assumptions_open": conf, "test_first": len(test_first),
        "principles_cited": {p: next((k for k in ("adopted", "retired") if principles.get(p, "").startswith(k)), "candidate" if p in principles else "undefined") for p in sorted(cited, key=lambda x: int(x[1:]))},
    }
    if v2:
        r.summary["layout"] = "v2"
        r.summary["principles_cited"] = dict(sorted(cited_v2.items()))
    changes = [c["change"] for c in content.values() if c["change"]]
    if changes:
        r.summary["content"]["change"] = {k: changes.count(k) for k in CHANGES}
    return r


def render(folder: Path, r: Report) -> str:
    s = r.summary
    out = [f"Trace check: {folder.name}", ""]
    if s:
        if s.get("layout") == "v2":
            out.append("Layout: schema v2 design folder (the UX hub and stage notes are parts)")
        out.append("Stages: " + "; ".join(f"{k} {v}" for k, v in s["stages"].items()))
        c = s["content"]
        out.append(f"Roles {s['roles']} (primary {', '.join(s['primary_role']) or 'none'}); tasks {s['tasks']} ({s['primary_tasks']} primary; top {', '.join(s['top_tasks']) or 'none'})")
        merged = f", {c['merged']} merged into another item" if c["merged"] else ""
        out.append(f"Content {c['inventoried']}: {c['visible']} visible by default, {c['secondary']} secondary{merged}, {c['removed']} removed")
        if c.get("change"):
            ch = c["change"]
            out.append(f"Change: {ch['new']} new, {ch['changed']} changed, {ch['existing']} existing")
        out.append(f"Groups {s['groups']}, secondary views {s['secondary_views']}, brief elements {s['brief_elements']}")
        a = s["assumptions_open"]
        if sum(a.values()):
            out.append(f"Open assumptions: {a['low']} low, {a['medium']} medium, {a['high']} high confidence; {s['test_first']} low-confidence ones would change a decision (test these first)")
        if s["principles_cited"]:
            out.append("Principles cited: " + ", ".join(f"{p} ({v})" for p, v in s["principles_cited"].items()))
        out.append("")
    out.append(f"Errors: {len(r.errors)}")
    out += [f"  - {e}" for e in r.errors]
    out.append(f"Warnings: {len(r.warnings)}")
    out += [f"  - {w}" for w in r.warnings]
    out.append("")
    out.append("Result: " + ("CLEAN" if not r.errors else "FIX ERRORS BEFORE THE GATE"))
    return "\n".join(out)


def main(argv: list[str]) -> int:
    # Note names can hold any character; a Windows console or pipe defaults to cp1252.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    p = Path(args[0]).expanduser().resolve()
    folder = p.parent if p.is_file() else p
    if not folder.is_dir():
        print(f"not a folder: {folder}", file=sys.stderr)
        return 2
    r = check(folder)
    if "--json" in argv:
        print(json.dumps({"errors": r.errors, "warnings": r.warnings, "summary": r.summary}, indent=2))
    else:
        print(render(folder, r))
    return 1 if r.errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
