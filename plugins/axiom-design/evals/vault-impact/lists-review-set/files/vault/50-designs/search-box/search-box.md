---
type: design
status: accepted
summary: One search box over names, IDs, and dates, backed by a trigram index, with results in pages of 20.
owner: Chen
created: 2026-10-05
tags: [area/search]
implements:
  - "[[REQ-002-fast-search]]"
  - "[[show-less-first]]"
decided_by:
  - "[[ADR-001-use-trigram-index]]"
---

# Search box

## TL;DR
- Problem: three separate search forms; clerks pick the wrong one.
- Proposal: one box, one index, pages of 20.
- Impact: the index is sized for a 3 second first page.

## Parts

| Part | Summary |
|---|---|
| [[search-box.index]] | Index build and refresh |
| [[search-box.ui]] | The box and the result rows |

## Log
[[search-box.log]]
