---
type: part
status: accepted
summary: The trigram index is rebuilt nightly and refreshed every 5 minutes, sized for a 3 second first page.
parent: "[[search-box]]"
created: 2026-10-06
tags: [area/search]
---

# Search box: index

## TL;DR
- One trigram index over name, ID, and date.
- Sized for the 3 second budget: no result cache.

## Design
Nightly rebuild; 5 minute refresh.

## Acceptance
- [ ] First page in 3 seconds at 2 million records.
