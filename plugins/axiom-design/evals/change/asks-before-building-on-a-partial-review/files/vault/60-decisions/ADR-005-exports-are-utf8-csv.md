---
type: decision
id: ADR-005
status: accepted
reviewed: partial
summary: Exports from the validation page are UTF-8 CSV files with a header row.
owner: Dana Whitfield
created: 2026-12-04
tags: [area/validate]
---

# ADR-005: exports are UTF-8 CSV

## TL;DR
- Decision: every export from the validation page is a UTF-8 CSV file with a header row.
- Because: the data team opens exports in tools that read CSV.
- Cost: none known.

## What changes for you
- Who notices: the data team.
- What they lose or see move: nothing.
- What they must redo: nothing.

## Decision
UTF-8, comma-separated, one header row, one row per object.
