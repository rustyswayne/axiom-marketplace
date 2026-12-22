# Conventions

What every UX flow note follows. The trace check parses the IDs and links described here, so small deviations, such as a heading that reads `### T1: Find overdue items` instead of `### T1`, will show up as errors.

**In a schema v2 vault**, `vault-v2.md` replaces four sections of this file: Folder and file names, Frontmatter, Status, and the `[[UX Principles#P1|P1]]` link form. The IDs, the other link forms, the formatting rules, and the review block are the same there (the review block's heading is `## TL;DR`).

## Folder and file names

```
UX/YYYY-MM-DD-{slug}/
  YYYY-MM-DD-{slug}.md            hub
  YYYY-MM-DD-{slug}-1-roles.md
  YYYY-MM-DD-{slug}-2-tasks.md
  YYYY-MM-DD-{slug}-3-content.md
  YYYY-MM-DD-{slug}-4-ia.md
  YYYY-MM-DD-{slug}-5-flows.md
  YYYY-MM-DD-{slug}-6-brief.md
```

- **Date:** the day the hub was created. Every note in the folder uses that same date.
- **Slug:** two to four words, lowercase, hyphenated.
- The slug is in every file name so that wikilinks stay unique across the vault.
- **Principles:** one note for the whole product, `UX/UX Principles.md` (tag `type/ux-principles`), beside the feature folders, not inside one. See `principles.md`.

## Frontmatter

**Stage note:**

```yaml
---
tags:
  - status/draft
  - type/ux-flow-stage
project: "[[{project}]]"
umbrella: "[[YYYY-MM-DD-{slug}]]"
stage: 3
stage_name: Content inventory
status: Draft
primary_role: "Implementation team member"
approved_by: ""
approved_on: ""
---
```

**Hub:**

- tags `status/draft` and `type/ux-flow-hub`
- `project`, `status`, `current_stage` and `primary_role`
- `related_design` (an existing design doc, if any) and `ux` (its `_ux/` companion, if any)

Property names use underscores, matching the vault's `related_design`. Bases reads these properties; the vault's other notes keep status only in a tag and a body line.

## Status

| Status | Tag | Meaning |
|---|---|---|
| Draft | `status/draft` | Being written |
| Proposed | `status/proposed` | Waiting at its gate |
| Accepted | `status/accepted` | Approved by a person; the next stage may start |
| Superseded | `status/superseded` | Replaced after an earlier stage changed |

Whenever the status changes, keep these three in step:

- the `status:` property
- the `status/*` tag
- the `**Status:**` line under the title

On approval, also set `approved_by` and `approved_on`, add a Status History row, and update the hub's Stages table.

## IDs

| ID | Item | Where it's defined | Form |
|---|---|---|---|
| R1 | Role | Stage 1 | `### R1` heading with `**Role:**` and `**Priority:** Primary` or `Secondary` field lines |
| T1 | Task | Stage 2 | `### T1` heading with a `**Role:**` link, plus a row in its role's task table |
| C1 | Content item | Stage 3 | A row of the `## Inventory` table, first column `C1` |
| G1 | Default-view group | Stage 4 | `### G1` heading with `**Topic:**`, `**Serves:**`, `**Holds:**` |
| V1 | Secondary view | Stage 4 | `### V1` heading, with the same fields as a group plus `**Reached from:**` |
| F1 | Flow | Stage 5 | `## F1` heading with `**Task:**`, `**Role:**`, steps, and `**Error & empty states:**` |
| B1 | Brief element | Stage 6 | A row of the `## Default view` or `## Secondary views` table, first column `B1` |
| Q1 | Interview question | Any stage | A row of the Interview table |
| P1 | Product principle | `UX/UX Principles.md` | `## P1` heading with `**Topic:**`, `**Principle status:**` (Candidate, Adopted or Retired) and `**Over:**` |

Further rules:

- Headings are the ID alone. The label goes on a `**Topic:**` or `**Task:**` line. This matches the vault's `## D1`, `## S1` and `## U1` companions.
- Number IDs from 1 within each feature. Never renumber an ID after its stage is Accepted. Later stages link to it.
- An item that's cut keeps its ID, so its row in Removed / deferred stays traceable.

## Links

- **Role:** `[[YYYY-MM-DD-{slug}-1-roles#R1|R1]]`
- **Task:** `[[YYYY-MM-DD-{slug}-2-tasks#T1|T1]]`
- **Content:** `[[YYYY-MM-DD-{slug}-3-content#Inventory|C4]]`. Obsidian can't link to a table row, so the link lands on the Inventory table and the alias names the row. The trace check reads the alias.
- **Group or view:** `[[YYYY-MM-DD-{slug}-4-ia#G2|G2]]`
- **Flow:** `[[YYYY-MM-DD-{slug}-5-flows#F1|F1]]`
- **Principle:** `[[UX Principles#P1|P1]]`. Unlike feature IDs, P numbers are shared by every feature, so they're never renumbered; a principle that's dropped is marked Retired.
- **Inside a table**, escape the pipe: `[[…-2-tasks#T1\|T1]]`.
- **In stage 2's own task tables**, link to the note's own headings: `[[#T1\|T1]]`.
- A field holding several links separates them with commas: `**Holds:** [[…#Inventory|C2]], [[…#Inventory|C3]]`.

## Default view values (stage 3)

- `Visible`
- `Secondary: <where it goes>`
- `Merged: C#`: the item's information now lives in another item (six status columns merged into one list of open items). Counted apart from Removed, so the simplification counts don't overstate the cutting.
- `Removed`

Every item that isn't `Visible` must also appear, by ID, in the note's Removed / deferred table with a reason.

## Change values (stage 3)

When there's a screen today, the Inventory's Change column says, for each item:

- `New`: not on today's screen
- `Changed`: on today's screen, but different (wording, position, form, or merged with another item)
- `Existing`: on today's screen as it is, including items that are now moved or removed

The trace check counts them. A redesign that's mostly Existing items with new Default view values is a reshuffle; that's often fine, but the reviewer should know. Drop the column for a screen that doesn't exist yet.

## Removed / deferred table

```markdown
| Item | Decision | Reason | Revisit if |
|---|---|---|---|
| C19 Supply map | Moved to secondary view (Coverage) | Answers a weekly question usually asked by someone else | The team starts its day from the map |
```

- **Decision:** Removed, Moved to secondary view (and where), Deferred (to a later release or another flow), or Merged into C#.
- **Reason:** cite a principle when one decided the cut: "Restates the list in the data model's order ([[UX Principles#P1\|P1]])". Don't cite one that didn't; a plain reason is better than a borrowed one.
- The brief doesn't repeat these tables: it has one line per stage linking to them, plus a table for anything cut while writing the brief.

## Interview table

```markdown
| # | Question | Answer | Source | Confidence |
|---|---|---|---|---|
| Q1 | Whose day is worst if this page is wrong? | The implementation team's | [[2026-10-22-authoring-and-onboarding-flow]] §1 | Medium |
| Q2 | How often do they register a system? | Monthly, during onboarding | *assumed* | Low |
```

An answer goes under Assumptions & open questions too only if being wrong would change a decision in the note.

## Assumptions & open questions

```markdown
- [ ] **Assumption:** the team works top-down through the list. *Confidence:* Medium. *If wrong:* the list needs a way to reorder it, which is new content (reopens stage 3). *How we'd find out:* watch the fourth session.
- [ ] **Question:** does the page change after go-live?
```

Only guesses that would change a decision belong here; each says what on its `*If wrong:*` line. The rest stay in the Interview table. Every open assumption gets a confidence, so the reviewer reads the shakiest first:

- **High:** observed, or stated by the people who'd know (a session, a ticket, the role itself)
- **Medium:** inferred from a design doc, a decision record or a related feature
- **Low:** a guess, including every *assumed* interview answer nobody has confirmed

The trace check warns on an open assumption with no confidence or no *If wrong:*, and counts the Low-confidence ones that would change a decision: those are the ones to test first.

## Review this block

Every stage note starts with a four-line **Review this** block, filled in when the stage is proposed: Decided, Most likely to be disputed, Would change a decision if wrong, and Your call. It's what a reviewer reads first, in the note itself. The trace check warns when a stage past Draft has it empty. If the `euxlab-evidence-standards` skill is available, its grades can sit beside the confidence; they don't replace it.

## Formatting

The vault's rules:

- One line per paragraph: no hard-wrapped prose. Obsidian renders single newlines as line breaks.
- US English.
- Field lines in a block end with two spaces, so they render on separate lines.
- Run `check_md_format.py` on every note you write.

## Outside the vault

When there's no vault:

- Write to `./ux-flow/YYYY-MM-DD-{slug}/` or wherever the user says.
- Put a principles note, if there is one, at `./ux-flow/UX Principles.md`, beside the feature folders. The trace check looks for it up to three folders above the feature, and never above the vault root, the `ux-flow/` folder, or the repo root.
- Replace or drop the `project` link.

Everything else stays the same, so the trace check still works.
