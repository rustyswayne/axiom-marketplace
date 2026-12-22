---
type: decision
id: ADR-003
status: proposed
summary: We will write the finance export straight into finance's warehouse table, instead of sending it through the integration queue.
owner: Dana Whitfield
created: 2026-12-02
tags: [area/export]
supersedes: ["[[ADR-001-exports-use-integration-queue]]"]
---

# ADR-003: the finance export writes directly

## TL;DR
- Decision: the finance export writes straight into finance's table.
- Because: the queue adds a day of delay for this one export.
- Cost: ADR-001 no longer holds; this export loses the queue's retries and audit trail.

## Decision
Direct writes to the finance warehouse table for the finance export.
