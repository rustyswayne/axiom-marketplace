# UX flow in a schema v2 vault

Read this when `find_vault.py` prints `layout: v2`. It replaces five things in the skill and in `conventions.md`: where the notes live, what they are named, their properties, how status is kept, and how principles are cited. Everything else is unchanged: the six stages, the interviews, the cutting rule, the IDs and links inside a note, the gates, and the trace check.

`<vault>` below is the `vault:` folder that `find_vault.py` printed.

## Where the notes live

A UX flow lives in its design's folder, as parts of that design:

```
50-designs/{slug}/
  {slug}.md                 the design hub (the design-docs skill owns it)
  {slug}.log.md             the design's log: one row per gate change
  {slug}.ux.md              the UX hub
  {slug}.ux-1-roles.md
  {slug}.ux-2-tasks.md
  {slug}.ux-3-content.md
  {slug}.ux-4-ia.md
  {slug}.ux-5-flows.md
  {slug}.ux-6-brief.md
```

- **No dates in names.** The slug is two to four words, lowercase, with hyphens, and unique across the vault. `created` holds the date.
- **One UX flow per design folder.** A second screen is its own design, with its own folder.
- **The design exists already:** use its folder and its slug. Ask its owner before adding a row for `[[{slug}.ux]]` to the design hub's Parts table.
- **UX comes first, and there is no design yet:** the script below creates a draft design hub and a log, so the UX notes have a valid `parent`. Say that you did.
- There is no `UX/` folder, and no project link.

## Create a note: render it, never copy a template

`<skill-dir>` stands for the skill's folder (the one with `SKILL.md`), not this file's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/ux_flow_note.py" hub --vault "<vault>" --slug {slug} --title "Feature title" --area {area}
uv run "<skill-dir>/../../scripts/ux_flow_note.py" 3   --vault "<vault>" --slug {slug} --title "Feature title" --area {area}
```

`hub` writes the UX hub; `1` to `6` write a stage note. `--area` is one of the areas in `<vault>/_meta/vault.json`. The script takes the same template the legacy layout uses and writes it with v2 properties and names, so every section and placeholder is there to fill in.

- It never overwrites a note.
- A stage note needs the UX hub, and the stage before it must be `accepted` or `done`. The script refuses otherwise, so a stage cannot be started ahead of its gate.
- `--area` must be one of the vault's areas, when the vault lists any.
- After it writes a stage note, turn that stage's name in the UX hub's Stages table from code into a link.

## Properties

The script writes these. Keep them as they are, and fill in the empty ones as the work goes on.

```yaml
---
type: part
status: draft
summary: "Stage 3 of the Supply overview UX flow: content inventory."
parent: "[[supply-overview]]"
created: 2026-12-02
tags: [area/supply]
depends_on:
  - "[[supply-overview.ux-2-tasks]]"
implements: []
stage: 3
stage_name: Content inventory
primary_role: ""
approved_by: ""
approved_on: ""
---
```

- `summary`: when you propose the stage, rewrite it to say what the stage decided, in 30 words or fewer. Keep the double quotes when it contains a colon.
- `implements`: add each principle a cut in this note cites.
- `primary_role`: set it on the UX hub and on every stage note once stage 1 is accepted. It is a property only: a v2 note has no `**Primary role:**` line in its body.
- The UX hub has `current_stage` in place of the stage properties. Update it at each approval.
- `tags` holds areas only. There is no status tag and no type tag.

## Status: one place

Status is the lowercase `status` property and nothing else. There is no status tag, no `**Status:**` line, no Status History table, and no status column in the UX hub's Stages table. The view `90-views/ux-flow.base`, embedded in the UX hub, shows each stage's status.

| Status | Meaning | Opens the next stage? |
|---|---|---|
| `draft` | Being written | No |
| `proposed` | Waiting at its gate | No |
| `accepted` | Approved by a person | Yes |
| `done` | Accepted, and built | Yes |
| `parked` | On hold | No |
| `superseded`, `dropped` | Replaced or abandoned; not part of the trace | n/a |

History is one row in the design's log for each gate change, with no copy of old text:

| When | Set | Log row |
|---|---|---|
| Proposing a stage | `status: proposed`, the `summary`, and the note's **TL;DR** block (the template's "Review this" block has this heading in a v2 note) | `ux-3-content proposed`, and why it is ready |
| Approval | `status: accepted`, `approved_by`, `approved_on`, the Gate checklist, and the UX hub's `current_stage` | `ux-3-content accepted`, "approved at the gate", and the approver |
| A simulated run | `approved_by: "Simulated (…)"` | Say that nobody reviewed it |
| Reopening | `status: proposed` on that stage and on every later stage that depends on it | One row per stage, with the reason |
| After stage 6 is accepted | `status: accepted` on the UX hub | `UX flow accepted; handed to visual design` |

## Principles

Each principle is its own note in `40-principles/`, with `domain: ux`. There is no product-wide principles note and there are no `P1`, `P2` numbers.

- **Find them:** `uv run "<skill-dir>/../../scripts/vault.py" "<vault>" index --type principle`.
- **Cite one by name** in the reason for a cut, for example `[[show-less-first]]`, and add it to the note's `implements`.
- **Adopted** means the principle's status is `accepted` or `done`. `draft` or `proposed` is a candidate: say so, because a cut that rests on it rests on a draft. `dropped` or `superseded` is retired and cannot carry a cut.
- **Proposing a candidate** means a new note from `<skill-dir>/../../assets/vault/managed/_meta/templates/principle.md` with `status: proposed`. Show it and ask first. Never set a principle to `accepted` yourself: the team adopts principles together.

## Handoff

There is no `_ux/` companion note. The brief's Handoff section holds the Claude Design planning prompt, and the design hub's Parts table lists `[[{slug}.ux]]`. The design's own parts are written with `axiom-design:design-docs`.

## Checks

```bash
uv run "<skill-dir>/../../scripts/trace_check.py" "<vault>/50-designs/{slug}"
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" lint
uv run "<skill-dir>/../../scripts/check_md_format.py" "<vault>/50-designs/{slug}/{slug}.ux"*.md
```

In a design folder the trace check looks only at the UX hub and the stage notes; the design hub, other parts, and the log are not part of the trace. On top of its usual findings it reports a status tag, a `**Status:**` line, a status that is not lowercase, and a principle cited by number as errors. Fix every trace error and every lint error before proposing, and paste the trace summary into the UX hub's Trace check section with the date.
