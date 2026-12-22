---
type: design
status: accepted
summary: A job at 02:00 sends yesterday's bed occupancy, one row per unit, to finance through the integration queue.
owner: Dana Whitfield
created: 2026-11-20
tags: [area/export]
decided_by:
  - "[[ADR-001-exports-use-integration-queue]]"
---

# Nightly export

## TL;DR
- Problem: finance rekeys occupancy by hand each morning.
- Proposal: one nightly job through the integration queue.
- Impact: finance has the numbers by 06:00.

## Parts

| Part | Summary |
|---|---|
| [[nightly-export.job]] | The job |

## Log
[[nightly-export.log]]
