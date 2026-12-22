---
type: change
schema: "2.9.0"
status: in-progress
summary: The skipped-table message spells "skipped" correctly.
owner: Morgan
created: "2026-12-09"
tags: [area/validate]
changes: []
depends_on: []
ado: [2009]
pr: 2010
closes_by: 
close_draft: 
closed_on: 
merged_by: 
approved_by: 
confirmed_by: 
tasks_done: 1
tasks_total: 1
tasks_planned: 1
---

# Fix skip typo

## TL;DR
- **Outcome:** the skipped-table message reads "skipped", not "skiped".

## Evidence
A user reported the typo in the validation log.

## Delta
None. The message's wording is not described in any note.

## Relies on
Nothing.

## Why this way
- A one-word fix; no description changes.

## Acceptance
- [x] The message reads "skipped".

## Tasks
One task in `tasks/`.

## Close
Drafted when the PR opened.

1. **What can the product do now?** Nothing new; the skipped-table message is spelled correctly.
2. **What must someone running it do differently?** Nothing.
3. **Who must be told, and what must be migrated?** Nobody. Nothing to migrate.
