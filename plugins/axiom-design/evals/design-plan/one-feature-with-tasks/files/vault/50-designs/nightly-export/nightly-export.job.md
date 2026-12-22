---
type: part
status: accepted
summary: The export job reads yesterday's occupancy by unit at 02:00, sends it to the finance topic, and alerts operations if the queue rejects it.
parent: "[[nightly-export]]"
created: 2026-11-20
tags: [area/export]
---

# Nightly export: the job

## TL;DR
- Runs at 02:00 from the nightly scheduler.
- Reads `occupancy_by_unit` for yesterday and sends the rows to the `finance.occupancy` topic.
- The queue client retries three times; after that the job alerts operations.

## Design
One function registered with the scheduler. It has no state of its own: a rerun for the same day sends the same rows, and finance keeps the latest.

## Acceptance
- [ ] A run sends one row per unit for yesterday.
- [ ] A queue failure after retries raises an operations alert and does not crash the scheduler.
- [ ] The job runs at 02:00.
