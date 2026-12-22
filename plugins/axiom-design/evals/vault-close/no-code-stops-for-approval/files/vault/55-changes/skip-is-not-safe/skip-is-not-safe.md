---
type: change
schema: "2.7.0"
status: in-progress
summary: A run with any skipped table is not safe for cutover.
owner: Sam
created: "2026-12-08"
tags: [area/validate]
changes:
  - "[[validate.rules]]"
ado: [2005]
closes_by: approval
close_draft: 
closed_on: 
merged_by: 
approved_by: 
confirmed_by: 
---

# Skip is not safe

## TL;DR
- **Outcome:** a run with any skipped table is not safe for cutover. A rule change only; the code already reads the rule from configuration.

## Evidence
The data team will not call a cutover safe while tables were never compared.

## Delta
### validate.rules
- A run is safe for cutover when every table's row count matches its source and no table was skipped.
- A skipped table is reported with its reason, and makes the run not safe.

## Acceptance
- [ ] The rules part says a skipped table makes the run not safe.

## Close
1. **What can the product do now?** A run with any skipped table is reported as not safe for cutover.
2. **What must someone running it do differently?** Clear or explain every skip before cutover.
3. **Who must be told, and what must be migrated?** The data team. Nothing to migrate.
