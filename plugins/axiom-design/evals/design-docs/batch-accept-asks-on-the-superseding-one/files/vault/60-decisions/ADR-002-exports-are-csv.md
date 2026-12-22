---
type: decision
id: ADR-002
status: proposed
summary: We will write every export as CSV with a header row, instead of each export choosing its own format.
owner: Dana Whitfield
created: 2026-12-01
tags: [area/export]
---

# ADR-002: exports are CSV

## TL;DR
- Decision: every export is CSV with a header row.
- Because: finance reads CSV today.
- Cost: none; no export has a format yet.

## Decision
CSV, UTF-8, one header row.
