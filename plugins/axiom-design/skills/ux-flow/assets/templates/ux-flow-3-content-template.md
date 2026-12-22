---
tags:
  - status/draft
  - type/ux-flow-stage
project: "[[{project}]]"
umbrella: "[[YYYY-MM-DD-{slug}]]"
stage: 3
stage_name: Content inventory
status: Draft
primary_role: ""
approved_by: ""
approved_on: ""
---

# Stage 3, content inventory: [Feature title]

**Status:** Draft | Proposed | Accepted  
**Date:** YYYY-MM-DD  
**Authors:** [names]  
**Hub:** [[YYYY-MM-DD-{slug}]]  
**Tasks:** [[YYYY-MM-DD-{slug}-2-tasks]]

---

Every piece of content or data anyone has asked for, each mapped to the task it serves. This is where the feature list gets cut. Nothing is left out of the inventory: something that's cut stays as a row marked Removed, so the reviewer sees what went and why.

**The cutting rule.** An item is visible by default only if it serves a primary-role task that is frequent or critical. An item that serves only secondary roles, or only rare tasks, moves to a secondary view. An item that serves no task is removed, unless someone names the task it serves, in which case that task goes into stage 2 first.

**When the rule ties.** Where two items serve tasks of the same weight and only one can stay, a product principle from [[UX Principles]] decides, and the reason cites it (`[[UX Principles#P1|P1]]`). If no principle decides it, say so: it's a judgment call for the reviewer.

## Review this

Filled in when the stage is proposed, so a reviewer opening this note knows where to look first. Keep it to these four lines.

- **Decided:** [the stage's main decision in one sentence]
- **Most likely to be disputed:** [the one or two cuts or choices someone will push back on, with IDs]
- **Would change a decision if wrong:** [the Low-confidence assumptions below that matter most]
- **Your call:** [judgment calls, and any cut that rests on a candidate principle]

## Interview

| # | Question | Answer | Source | Confidence |
|---|---|---|---|---|
| Q1 | | | [name, date] or *assumed* | High / Medium / Low |

## Inventory

Links to content items land on this table; the alias (`C1`) names the row. Default view is `Visible`, `Secondary: [where]`, `Merged: C#` (its information now lives in another item), or `Removed`. Change says whether the item is `New`, `Changed` or `Existing` on today's screen; drop the column for a screen that doesn't exist yet.

| ID | Content | Serves | Needed by | Default view | Change | Notes |
|---|---|---|---|---|---|---|
| C1 | | [[YYYY-MM-DD-{slug}-2-tasks#T1\|T1]] | [[YYYY-MM-DD-{slug}-1-roles#R1\|R1]] | Visible | Existing | |

## Not linked to a task

Items here were asked for but serve no listed task. Each is removed unless someone names its task by the gate.

| ID | Content | Asked for by | Decision |
|---|---|---|---|
| | | | Removed / task added as T# |

## Simplification

| | Count |
|---|---|
| Inventoried | |
| Visible by default | |
| Moved to a secondary view | |
| Merged into another item | |
| Removed | |
| New / changed / existing | |

## Removed / deferred

Every item that isn't Visible, with its reason. Where a principle decided it, cite it in the reason.

| Item | Decision | Reason | Revisit if |
|---|---|---|---|
| C# [name] | Removed / Moved to secondary view / Merged into C# / Deferred | | |

## Assumptions & open questions

Only the guesses that would change a decision in this note if wrong. Interview answers that wouldn't stay in the Interview table.

- [ ] **Assumption:** *Confidence:* High / Medium / Low. *If wrong:* [what it would change: an item, a cut, a stage to reopen] *How we'd find out:* 
- [ ] **Question:** 

## Gate

- [ ] Every item links to at least one task, or sits under Not linked to a task with a decision
- [ ] Every Visible item serves a primary-role task that is frequent or critical
- [ ] Every item that isn't Visible appears under Removed / deferred with a reason
- [ ] The reviewer has read the Removed list and would defend it to whoever asked for those items

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| YYYY-MM-DD | Draft | Initial version |
| | Proposed | (at the gate) |
| | Accepted | (approved by [name]) |
