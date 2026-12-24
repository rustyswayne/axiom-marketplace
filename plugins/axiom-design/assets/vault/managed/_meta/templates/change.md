---
type: change
schema: "2.14.0"
status: proposed
summary: 
owner: 
created: "{{date}}"
tags: []
parent: 
order: 
epic: 
changes: []
depends_on: []
implements: []
decided_by: []
ado: []
repo: 
pr: 
blocked: 
closes_by: 
close_draft: 
closed_on: 
merged_by: 
approved_by: 
confirmed_by: 
tasks_done: 0
tasks_total: 0
tasks_planned: 
---

# {{title}}

## TL;DR
- **Outcome:** one sentence.
- **Why:** 
- **Open:** 
- **What changes for you:** what anyone loses, sees move, or must redo, in plain words, or "nothing".
- **Decisions:** one line per note in `decided_by`: what it changes for people.

## Evidence
What was seen that calls for this change.

## Delta
One heading per note in `changes`: what it will say after the merge. A change that alters no note, such as a spelling fix, writes "None."

## Relies on
One row per note in `depends_on`: what must keep holding, and whether it was checked.

| Note | Must keep holding | Checked |
|---|---|---|

## Why this way
Rejected options, one line each.

## Acceptance
- [ ] 

## Tasks
One note per task in `tasks/`. Each row links its task note and names the tasks it needs. `vault.py tasks <change> --table` prints this table from the task notes; write it here when the tasks are planned or one is added.

| ID | Task | Intent | Needs |
|---|---|---|---|

### Where the tasks stand
This table is live: the same tasks, with status and commit. `vault.py tasks <change>` prints it outside Obsidian, with the tasks that can start.

![[change-tasks.base]]

## Close
Drafted when the PR opens, kept current through review, applied after the merge. "Nothing" is a valid answer; write it.

1. **What can the product do now?** 
2. **What must someone running it do differently?** 
3. **Who must be told, and what must be migrated?** 
