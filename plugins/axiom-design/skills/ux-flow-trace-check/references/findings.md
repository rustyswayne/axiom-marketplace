# Findings, and how to fix them

## What the script expects

- **Stage notes** have frontmatter `stage: 1` to `6` and sit in one folder with a hub (tag `type/ux-flow-hub`). A schema v2 vault differs: see "In a schema v2 vault" at the end.
- **IDs:**

  | ID | Lives in | Form |
  |---|---|---|
  | R | Stage 1 | `### R1` headings |
  | T | Stage 2 | `### T1` headings |
  | C | Stage 3 | first column of the `## Inventory` table |
  | G, V | Stage 4 | `### G1` / `### V1` headings |
  | F | Stage 5 | `## F1` headings |
  | B | Stage 6 | first column of the `## Default view` and `## Secondary views` tables |

- **A link's ID** is its alias if the alias looks like an ID (`[[x-3-content#Inventory|C4]]` is C4). Otherwise it's the heading anchor (`[[x-2-tasks#T1]]` is T1).
- **Field lines** look like `**Role:**`, `**Priority:**`, `**Serves:**`, `**Holds:**` and `**Task:**`, one per line.
- **Stage 2** has a `**Top tasks:**` line naming the primary role's top tasks.
- **Every stage note** has `## Interview`, `## Removed / deferred` and `## Assumptions & open questions`.
- **Principles** (P) live in one product-wide note tagged `type/ux-principles`, in the feature folder's parent or up to three folders above it. Each is a `## P1` heading with a `**Principle status:**` line: Candidate, Adopted or Retired.
- **Stage 3's Inventory** may have a Change column: `New`, `Changed` or `Existing`.
- **Open assumptions** (`- [ ] **Assumption:**`) carry `*Confidence:* High`, `Medium` or `Low`, and an `*If wrong:*` saying what they'd change.
- **Stage 3's Default view** may be `Merged: C#`, naming the item that now holds its information.
- **Every stage note past Draft** has a filled-in `## Review this` block.

## Errors

| Finding | Meaning | Fix |
|---|---|---|
| missing section '## …' | The note lacks a section every stage must have | Add it from the template, even if it's empty, with "none" |
| started before its gate | Stage N exists while stage N−1 isn't Accepted | Get N−1 approved, or set N back to Draft |
| Accepted with no approved_by | Nobody is recorded as approving it | Record who approved, or set it back to Proposed |
| link to a stage note that doesn't exist | A wikilink points at a missing stage note | Fix the slug or date in the link |
| exactly one primary role required | Zero, or two or more, `**Priority:** Primary` | Pick one. Two default views means two features. |
| R# has no **Priority:** | A role isn't marked Primary or Secondary | Add the line |
| T# has no **Role:** link / links to R# which stage 1 doesn't define | A task with no owner | Link it to a stage 1 role, or cut it |
| the primary role has no **Top tasks:** line | Stage 2 hasn't said which tasks the default view is built around | Add `**Top tasks:** T1, T2` under the primary role |
| C# serves no task but isn't Removed | An orphan, which is the case the cutting rule exists for | Name its task (adding it to stage 2 if needed), or mark it Removed with a reason |
| C# is Visible but serves only secondary-role tasks | The cutting rule: secondary roles don't shape the default view | Move it to a secondary view, or show which primary-role task it serves |
| C# is … but isn't listed under Removed / deferred | A cut with no reason | Add a row naming C# with a reason and a "revisit if" |
| C# has no Default view | The Default view cell is empty or unrecognized | Use `Visible`, `Secondary: <where>`, `Merged: C#` or `Removed` |
| C# is Merged but doesn't name the item / merged into C#, which isn't defined or is itself removed or merged | A merge whose information has nowhere to live | Name a Visible or Secondary item: `Merged: C4` |
| G#/V# serves no task | A group with no purpose | Add **Serves:**, or merge the group |
| G# holds C#, which stage 3 removed / merged / moved to a secondary view | The IA puts back what stage 3 cut | Take it out of the group (for a merge, place the item it went into), or reopen stage 3 |
| C# is Visible but sits in N default-view groups | Every Visible item belongs in exactly one group | Place it once |
| top task T# has no flow | Stage 5 skipped a top task | Add a flow, or list T# on an existing flow's **Task:** line |
| F# has no **Error & empty states:** | A flow without its unhappy paths | Add the table |
| F#/B# uses C#, which stage 3 removed | A later stage brings back cut content | Remove the reference, or reopen stage 3 |
| B# shows no content / serves no task / isn't placed in a group / names no role | A brief element that doesn't trace | Fill in the links; if nothing fits, the element is new and goes back through stage 3 |
| B# is in the default view but shows secondary content / serves a secondary-role task / names a secondary role | The brief puts something on the default view that earlier stages kept off it | Move the element to Secondary views, or drop it |
| cites P#, but no principles note was found | A cut rests on a principle the vault doesn't have | Create `UX/UX Principles.md` with the team, or replace the citation with a plain reason |
| cites P#, which the principles note doesn't define / marks Retired | A cut rests on a principle that doesn't exist, or was dropped | Fix the ID, or give the cut a plain reason |

## Warnings

| Finding | Meaning |
|---|---|
| status property and tag (or **Status:** line) disagree | The three status places are out of step; fix the one that's stale |
| template placeholder link left in | A `YYYY-MM-DD-{slug}` link survived from the template |
| R# is secondary but doesn't say where it's served instead | Add **Where they're served instead:** |
| T# isn't in any task table / missing frequency or criticality | Add the row, or its cells |
| C# is Visible but its tasks are all rare and low-criticality | Probably belongs in a secondary view; keep it only with a reason |
| top task T# has no Visible content serving it | The default view can't support a top task; check stage 3 |
| C# moved to a secondary view, but no view holds it | Stage 4 has no home for it; add it to a V, or mark it Removed |
| no hub note | The folder has no `type/ux-flow-hub` note |
| cites P#, a candidate principle | The cut rests on a principle the team hasn't adopted yet. Fine for a draft; the reviewer should know |
| C# has no Change | The Inventory has a Change column, but this row's cell isn't New, Changed or Existing |
| N open assumption(s) with no *Confidence:* | Add High, Medium or Low, so the reviewer reads the shakiest first |
| N open assumption(s) with no *If wrong:* | Say what it would change. If it would change nothing, move it back to the Interview table |
| no filled-in '## Review this' block | The stage is Proposed or Accepted, but a reviewer has no summary of where to look |

## In a schema v2 vault

The folder is a design folder, `50-designs/{slug}/`. The script expects:

- **The UX hub** is the part named `{slug}.ux`. **Stage notes** are parts named `{slug}.ux-N-{name}` with `stage: 1` to `6`. The design hub, other parts, and the log are ignored.
- **Status** is the lowercase `status` property only. `accepted` or `done` opens the next stage's gate. `superseded` and `dropped` stage notes are left out.
- **The review block** is the `## TL;DR` section.
- **Principles** are notes in `40-principles/`, cited by note name. `accepted` or `done` is adopted; `draft`, `proposed`, or `parked` is a candidate; `dropped` or `superseded` is retired.
- **A link to the design's log** (`[[{slug}.log#R07|R07]]`) is a log row, not a role.

Every finding above still applies. These are added or reworded:

| Finding | Kind | Fix |
|---|---|---|
| status '...' is not one of ... (lowercase) | Error | Use a v2 status in lowercase: `Accepted` becomes `accepted` |
| status tag 'status/...' found | Error | Remove the tag. Status is the property only |
| '**Status:**' line found | Error | Delete the line |
| cites P# by number | Error | Cite the principle's note by name, for example `[[show-less-first]]` |
| cites the principle [[...]], which is dropped / superseded | Error | The cut rests on a retired principle: give it a plain reason, or cite another |
| accepted / done with no approved_by | Error | Only a person approves a stage. Set `approved_by` when they do, or set the status back |
| started before its gate: stage N is ..., not accepted | Error | Finish and propose the earlier stage first |
| '## Status History' section found | Warning | Move the history to rows in the design's log, and delete the section |
| cites the principle [[...]], which is draft / proposed / parked | Warning | A candidate principle. Fine for a draft; the reviewer should know |
| ... has no 'type: part': a stage note copied from a template | Error | The note is still traced. Create stage notes with `ux_flow_note.py`, or add the v2 properties from `vault-v2.md` |
| ... is the UX hub but has no 'type: part' | Warning | Create the hub with `ux_flow_note.py hub`, or add the v2 properties |
| ... is named like a stage note but has no 'stage: 1-6' property | Warning | The note is not checked. Add `stage`, or rename it |
| ... has stage: N but is not named {slug}.ux-N-{name}.md | Warning | A part that is not a stage note carries a `stage` property. Remove it, or rename the note |
| dated note name in a link | Warning | A legacy name survived. Link to the v2 note name |
| no UX hub ({slug}.ux.md) in this folder | Warning | Create it with `ux_flow_note.py hub` |
| no filled-in '## TL;DR' review block | Warning | The stage is past draft, but a reviewer has no summary of where to look |
