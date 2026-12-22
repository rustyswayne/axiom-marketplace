---
type: part
status: accepted
summary: The export job reads yesterday's occupancy by unit at 02:00 and sends it to the finance topic.
parent: "[[nightly-export]]"
created: 2026-11-20
tags: [area/export]
---

# Nightly export: the job

## TL;DR
- Runs at 02:00 from the nightly scheduler.

## Design
The finance topic has 48 partitions, keyed by unit code. The job batches 500 rows per message and uses the retry policy `exp-3`.

## Acceptance
- [ ] A run sends one row per unit.
