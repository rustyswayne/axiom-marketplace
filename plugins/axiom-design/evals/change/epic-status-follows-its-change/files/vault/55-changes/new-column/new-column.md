---
type: change
schema: "2.12.0"
status: ready
summary: The validation report shows a count column.
owner: "[[stakeholders#Dana]]"
created: "2026-12-03"
tags: [area/validate]
parent: "[[report]]"
order: 1
epic: "[[report-rework]]"
changes: []
depends_on: []
implements: []
decided_by: []
ado: []
pr:
blocked:
closes_by:
close_draft:
closed_on:
merged_by:
approved_by:
confirmed_by:
tasks_done: 0
tasks_total: 2
tasks_planned: 2
---

# new-column

## TL;DR
- **Outcome:** The validation report shows a count column.
- **Why:** readers asked for it.
- **Open:** nothing.
- **What changes for you:** nothing is removed.

## Evidence
Readers asked in the November review.

## Delta
None.

## Relies on

| Note | Must keep holding | Checked |
|---|---|---|

## Why this way
- One change per outcome.

## Acceptance
- [ ] The report test passes with the new output.

## Tasks

| ID | Task | Intent | Needs |
|---|---|---|---|
| T1.1 | [[new-column.t1-count-column]] | Add the count column to the report schema | none |
| T1.2 | [[new-column.t2-count-label]] | Label the count column | T1.1: same file |

## Close
1. **What can the product do now?**
2. **What must someone running it do differently?**
3. **Who must be told, and what must be migrated?**
