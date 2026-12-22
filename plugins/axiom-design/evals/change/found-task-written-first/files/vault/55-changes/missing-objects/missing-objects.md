---
type: change
schema: "2.6.0"
status: in-progress
summary: The validation page lists the objects missing from the target, with counts.
owner: Alex
created: "2026-12-05"
tags: [area/validate]
changes:
  - "[[validate.experience]]"
depends_on:
  - "[[validate.rules]]"
ado: [2001]
pr: 
tasks_done: 1
tasks_total: 2
tasks_planned: 2
---

# Missing objects

## TL;DR
- **Outcome:** the validation page lists the objects missing from the target, with counts.

## Evidence
Engineers could not tell which objects were missing without a query.

## Delta
### validate.experience
A panel under the summary lists the missing objects, with counts. It shows zero when none are missing.

## Relies on

| Note | Must keep holding | Checked |
|---|---|---|
| validate.rules | Skipped tables do not change the result | yes |

## Why this way
- A separate page: one more place to look.

## Acceptance
- [ ] The panel shows the count of missing objects, including zero.

## Tasks
Two tasks in `tasks/`.

## Close
Written when the change closes.
