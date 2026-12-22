---
type: change
schema: "2.11.0"
status: proposed
summary: The validation report shows a count and an owner for each missing object.
owner: Alex
created: "2026-12-14"
tags: [area/validate]
changes:
  - "[[validate.experience]]"
depends_on:
  - "[[validate.rules]]"
implements: []
decided_by: []
ado: []
pr: 
tasks_done: 0
tasks_total: 0
tasks_planned: 
---

# Report columns

## TL;DR
- **Outcome:** the validation report shows a count and an owner for each missing object.
- **Why:** engineers copy the list by hand today.
- **Open:** nothing.
- **What changes for you:** nothing.

## Evidence
Engineers asked for it in the last two cutovers.

## Delta
### validate.experience
Each row of the missing-objects panel shows the object's count and its owner.

## Relies on

| Note | Must keep holding | Checked |
|---|---|---|
| validate.rules | Skipped tables do not change the result | yes |

## Why this way
- A separate page: one more place to look.

## Acceptance
- [ ] A report row carries a count and an owner.

## Tasks
One note per task in `tasks/`. Each row links its task note and names the tasks it needs. `vault.py tasks <change> --table` prints this table from the task notes; write it here when the tasks are planned or one is added.

| ID | Task | Intent | Needs |
|---|---|---|---|

## Close
Written when the change closes.
