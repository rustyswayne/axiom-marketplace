---
type: decision
id: ADR-001
status: accepted
summary: We will search with a trigram index in the main database, instead of a separate search engine.
owner: Chen
created: 2026-10-04
tags: [area/search]
depends_on:
  - "[[REQ-002-fast-search]]"
supersedes:
  - "[[ADR-002-separate-search-engine]]"
---

# ADR-001: use a trigram index

## TL;DR
- Decision: a trigram index in the main database.
- Because: it meets the 3 second budget with nothing new to run.
- Cost: slower than a search engine below 1 second.

## Context
The budget is 3 seconds.

## Decision
Trigram index.
