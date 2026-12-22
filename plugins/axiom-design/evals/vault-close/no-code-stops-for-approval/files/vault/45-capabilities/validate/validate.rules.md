---
type: part
schema: "2.6.0"
status: live
summary: What makes a run safe for cutover.
parent: "[[validate]]"
owner: Morgan (architect, for product)
verified: "2026-12-01"
created: "2026-12-01"
---

# Rules

- A run is safe for cutover when every table's row count matches its source.
- A skipped table is reported with its reason, and does not change the result.
