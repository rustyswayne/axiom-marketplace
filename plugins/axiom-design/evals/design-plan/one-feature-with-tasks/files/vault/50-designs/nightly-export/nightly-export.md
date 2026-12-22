---
type: design
status: accepted
summary: A job at 02:00 sends yesterday's bed occupancy, one row per unit, to finance through the integration queue.
owner: Dana Whitfield
created: 2026-11-20
tags: [area/export]
implements:
  - "[[REQ-001-daily-occupancy-export]]"
decided_by:
  - "[[ADR-001-exports-use-integration-queue]]"
---

# Nightly export

## TL;DR
- Problem: finance rekeys occupancy by hand each morning.
- Proposal: one nightly job that sends one row per unit through the integration queue.
- Impact: no change to the board itself.

## Parts

| Part | Summary |
|---|---|
| [[nightly-export.job]] | The job: what it reads, sends, and does on failure |

## Open questions

## Log
[[nightly-export.log]]
