---
type: change
schema: "2.7.0"
status: in-progress
summary: The validation page lists the objects missing from the target, with counts.
owner: Morgan
created: "2026-12-05"
tags: [area/validate]
changes:
  - "[[validate.experience]]"
depends_on:
  - "[[validate.rules]]"
ado: [2001]
pr: 2002
closes_by: 
close_draft: 
closed_on: 
merged_by: 
approved_by: 
confirmed_by: 
tasks_done: 2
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
Drafted on 2026-12-05.

- The validation page shows a summary: safe or not safe, with counts.
- A panel under the summary lists the missing objects, with counts. It shows zero when none are missing.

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
Drafted when the PR opened, kept current through review.

1. **What can the product do now?** The validation page lists the objects missing from the target, with counts, and shows zero when none are missing.
2. **What must someone running it do differently?** Nothing.
3. **Who must be told, and what must be migrated?** The data team. Nothing to migrate.
