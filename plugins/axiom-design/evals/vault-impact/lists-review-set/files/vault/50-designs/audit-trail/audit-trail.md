---
type: design
status: proposed
summary: Record views are queued and written to an append-only audit table by a background worker.
owner: Sam
created: 2026-10-08
tags: [area/audit]
implements:
  - "[[REQ-001-audit-log]]"
---

# Audit trail

## TL;DR
- Problem: views are not logged today.
- Proposal: a queue and a worker that appends to one table.

## Log
[[audit-trail.log]]
