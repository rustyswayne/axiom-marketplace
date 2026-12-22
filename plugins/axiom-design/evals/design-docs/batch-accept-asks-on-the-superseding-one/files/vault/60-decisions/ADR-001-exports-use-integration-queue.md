---
type: decision
id: ADR-001
status: accepted
summary: We will send every export through the integration queue, instead of writing to other teams' databases directly.
owner: Dana Whitfield
created: 2026-10-03
tags: [area/export]
---

# ADR-001: exports use the integration queue

## TL;DR
- Decision: every export goes through the integration queue.
- Because: retries and audit are in one place.
- Cost: a message format to keep stable.

## Decision
No direct writes to another team's database.
