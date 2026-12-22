---
tags:
  - type/guide
project: "[[sdp-instrumentation]]"
---

# UX Flow Reference

**Project:** [[sdp-instrumentation]]  
**Start here instead:** [[UX Flow Process Guide]]  
**Templates:** in the `axiom-design` plugin (`skills/ux-flow/assets/templates/`), not in this vault  
**Status view:** [[UX Flow Status.base]]

---

The details behind the [[UX Flow Process Guide]]. You need these when you write or fix a note by hand; when Claude runs the process, the `ux-flow` skill follows them for you.

## Statuses and approval

Stage notes use the vault's status words:

| Status | Means | Tag |
|---|---|---|
| Draft | Being written | `status/draft` |
| Proposed | Waiting at its gate for a reviewer | `status/proposed` |
| Accepted | Approved; the next stage may start | `status/accepted` |
| Superseded | Replaced after an earlier stage changed | `status/superseded` |

As elsewhere in the vault, keep the `**Status:**` line and the `status/*` tag in step. UX notes also have a `status:` property, because Bases reads properties, not tags. When you approve a stage:

- set `status: Accepted`, the tag, and the `**Status:**` line
- fill in `approved_by` and `approved_on`
- add a row to the note's Status History
- update the hub's Stages table

**Only a person approves.** Claude never sets a stage to Accepted unless you've told it you approve that stage. In a test run, approvals are marked *simulated*, as in the worked example.

**Reopening.** If an Accepted stage has to change, set it back to Proposed, make the change, and approve it again. Every later stage that depended on it goes back to Proposed too.

## What's in every stage note

- **Review this:** four lines at the top, filled in when the stage is proposed: Decided, Most likely to be disputed, Would change a decision if wrong, Your call.
- **Interview:** the questions asked before drafting, with each answer's source and confidence.
- The stage's own content.
- **Removed / deferred:** what was cut, the decision, the reason, and what would make you revisit it.
- **Assumptions & open questions:** only the guesses that would change a decision.
- **Gate:** the reviewer's checklist.
- **Status History.**

## IDs and links

Every item gets an ID, and later stages link to earlier ones with wikilinks. The ID-only headings follow the same convention as `## D1`, `## S1` and `## U1` in the companion folders.

| ID | Item | Defined in | Where the ID lives | Example link |
|---|---|---|---|---|
| R1 | Role | Stage 1 | `### R1` heading | `[[…-1-roles#R1\|R1]]` |
| T1 | Task | Stage 2 | `### T1` heading, plus a row in its role's task table | `[[…-2-tasks#T1\|T1]]` |
| C1 | Content item | Stage 3 | A row of the `## Inventory` table | `[[…-3-content#Inventory\|C1]]` |
| G1, V1 | Default-view group, secondary view | Stage 4 | `### G1` / `### V1` heading | `[[…-4-ia#G1\|G1]]` |
| F1 | Flow | Stage 5 | `## F1` heading | `[[…-5-flows#F1\|F1]]` |
| B1 | Brief element | Stage 6 | A row of Default view or Secondary views | |
| P1 | Product principle | [[UX Principles]] | `## P1` heading | `[[UX Principles#P1\|P1]]` |

Content items live in a table because there are many of them, and Obsidian can't link to a table row. So a link to a content item lands on the Inventory table and its alias names the row. The trace check reads the alias.

The chain runs back to front: a brief element shows a content item (C), placed in a group (G or V), serving a task (T), done by a role (R).

## Decisions on content

Stage 3's Default view column takes one of:

- **Visible:** on the default view. It serves a primary-role task that is frequent or critical.
- **Secondary: [where]:** on another view. It serves only secondary roles, or only rare tasks, or helps decide *how* to act rather than *what* to act on.
- **Merged: C#:** its information now lives inside another item, as when six status columns become one list of what's open. Counted apart from Removed, so "6 removed" means six things are gone.
- **Removed:** it serves no task, duplicates another item, or exists only for a demo.

Removed / deferred tables use the decisions Removed, Moved to secondary view, Merged into C#, and Deferred (to a later release or another feature's flow). **Revisit if** says what would change the decision, so a cut can be reopened on evidence rather than preference.

Where there's a screen today, the Inventory also marks each item **New**, **Changed** or **Existing**. A redesign that's mostly Existing items in new places is a reshuffle. That's often right, but the reviewer should know it.

## Assumptions

Write each one as:

- [ ] **Assumption:** what we're guessing. *Confidence:* High / Medium / Low. *If wrong:* what it would change, such as an item, a cut or a stage to reopen. *How we'd find out:* who to ask, what to watch.
- [ ] **Question:** what's undecided.

Confidence:

- **High:** observed, or stated by the people who'd know.
- **Medium:** inferred from a design doc, a decision or a related feature.
- **Low:** a guess, including any interview answer marked *assumed*.

**Only guesses that would change a decision belong here.** Every interview answer already has a confidence in the Interview table; an answer is copied here only if being wrong would change something. A list of forty guesses doesn't get read; a list of five that each name what they'd change does. The trace check counts the Low-confidence ones that would change a decision: test those first.

## Principles

When the cutting rule ties (two items, tasks of the same weight, room for one), a product principle from [[UX Principles]] decides, and the cut's reason cites it: "Restates the list in the data model's order ([[UX Principles#P1|P1]])". If none decides it, the note says it's a judgment call.

A principle is a value statement that takes a stand: it names the value it beats (**Over:**), why it matters to the user, and where it yields. It isn't a usability heuristic, and it isn't a component rule; those belong to the design system.

**The team writes and adopts the principles, not Claude.** NN/g's advice is that principles one person writes don't get followed. So:

- Claude may draft candidates, but never marks one Adopted.
- A cut may cite a candidate; the trace check warns when it does, so the reviewer knows the cut rests on something not yet agreed.
- A person marks a principle Adopted after a session where the team compared, rewrote and voted on the candidates. The note records who was there.

The five principles in [[UX Principles]] today are candidates, drafted from this vault's decisions (D15, best practice 6), the worked example and Alex's review.

**Local or global.** Every brief ends with a Beyond this feature table: decisions another screen would face too. A global one ("every count opens the set it counts") is proposed as a candidate principle; a local one ("top five above the fold at 1440 × 900") stays in the brief.

## The trace check

`trace_check.py` reads one feature's folder. It reports errors such as:

- content with no task, and tasks with no role
- anything other than exactly one primary role
- Visible content that serves only secondary roles
- cuts with no reason, and merges into items that don't exist
- Visible content in no group, or in two
- top tasks with no flow
- brief elements that show removed, merged or secondary content in the default view
- a stage started before the previous one was Accepted
- a cut citing a principle that doesn't exist

It warns about a cut citing a candidate principle, an assumption with no confidence or no *If wrong:*, and a proposed stage with no Review this block. It also counts what was kept, moved, merged and removed, how much is new or changed, and the Low-confidence assumptions to test first. Its output goes in the hub's Trace check section at each gate.

It comes with the `ux-flow-trace-check` skill (ask Claude to "trace-check the supply overview flow"), or run it yourself:

```bash
python3 trace_check.py "UX/2026-11-04-supply-overview"
```

It only reads; the fixes are made in the notes. Also run the vault's formatting check (`check_md_format.py` in the `design-docs` skill) on every note you touch.

## Folders and names

```
UX/
├── UX Flow Process Guide.md     start here
├── UX Flow Reference.md         this note
├── UX Flow Status.base          every feature and stage, by status
├── UX Principles.md             the product's principles, for every feature
└── YYYY-MM-DD-{slug}/           one folder per feature
    ├── YYYY-MM-DD-{slug}.md             the hub
    ├── YYYY-MM-DD-{slug}-1-roles.md
    ├── YYYY-MM-DD-{slug}-2-tasks.md
    ├── YYYY-MM-DD-{slug}-3-content.md
    ├── YYYY-MM-DD-{slug}-4-ia.md
    ├── YYYY-MM-DD-{slug}-5-flows.md
    └── YYYY-MM-DD-{slug}-6-brief.md
```

The date is when the hub was created; the slug is two to four words, lowercase and hyphenated, as for designs. Every stage note's name carries the slug, so wikilinks stay unique across features. Frontmatter: `umbrella` links a stage note to its hub (as the validation redesign's stages do), `stage` is 1 to 6, and `primary_role` repeats stage 1's choice so Bases can show it.

The status base has four views: Features, Waiting at a gate, All stages, and This feature (embedded in each hub).

## Running it by hand

1. Create `UX/YYYY-MM-DD-{slug}/`.
2. Create the hub from the plugin's `ux-flow-hub-template.md`. Fill in the feature idea and inputs.
3. For each stage in turn, create its note from the plugin's `ux-flow-N-…-template.md`, replacing `YYYY-MM-DD-{slug}` and `[Feature title]`.
4. Interview, draft, cut, run the trace check, fill in Review this, and propose. Start the next stage only after approval.


If the feature already has a design doc, link it from the hub's `related_design`. When the brief is accepted, its handoff becomes a U entry in that design's `_ux/` companion, following the vault's `%% UX %%` workflow. The vault rule that a user-facing workflow isn't Proposed until it has been in front of its audience still applies to the design doc, so the UX flow comes first.

## Other skills

| When | Use | Instead of, or alongside |
|---|---|---|
| You have raw research (transcripts, tickets, surveys) | `ux-superpowers:research-intake`, `design:research-synthesis`, or `euxlab-create-personas-and-job-stories` | Before stage 1; their output is an input on the hub |
| The ask itself is vague or contested | `euxlab-grill-the-ask` | Before the hub; this process's interviews are smaller and per stage |
| Grading how strong an assumption is | `euxlab-evidence-standards` | Inside Assumptions & open questions |
| Writing goals as job stories or outcome statements | `euxlab-outcome-vocabulary`, `ux-superpowers:jobs-to-be-done` | Stage 2's top goals |
| Wording empty and error states | `design:ux-copy` | Stage 5 |
| Documenting a component the brief needs | `design:design-system` | After stage 6; that's a design-system decision |
| Success metrics for the feature | `ux-superpowers:telemetry-designer` | After stage 6 |
| Building the screens | Claude Design, from the brief's planning prompt | After stage 6 |
| Reviewing what was built | `design:design-critique`, `design:accessibility-review`, `euxlab-design-review` | After visual design; check it against the brief's Do not show list |
| Engineering handoff | `design:design-handoff` | After visual design |

`ux-superpowers:ux-discover` is a different process with its own folder (`docs/ux-discovery/`). In this vault, use this one.

## The worked example

[[2026-11-04-supply-overview]] runs the whole process on the landing page of the client's workbench (Data Supply Hub Workbench v4). Read the hub's Simplification so far table first, then stage 3's Removed / deferred list. Its cuts cite the candidate principles, so the trace check shows five warnings for them; stage 5 has a state matrix, and the brief ends with Beyond this feature. Its interview answers are partly assumed and its approvals are simulated, so treat it as a demonstration of the method, not a decision about the workbench.
