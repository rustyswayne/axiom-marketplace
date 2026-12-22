---
type: design
status: accepted
summary: Export the bed board to the data warehouse every night through the integration queue.
owner:
created: 2026-11-21
tags: [area/export]
implements: ["[[REQ-001-nightly-export-window]]"]
---

# nightly-export

## TL;DR
- Problem: the warehouse has no bed data.
- Proposal: a nightly job sends the board through the integration queue.

## Problem
The warehouse has no bed data.

## Parts
| Part | Summary |
|---|---|

## Log
[[nightly-export.log]]
