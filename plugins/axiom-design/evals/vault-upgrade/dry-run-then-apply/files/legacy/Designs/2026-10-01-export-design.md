---
tags:
  - status/accepted
  - type/design
  - example
milestone: "M2"
discussions: "[[_discussions/2026-10-01-export-design]]"
snippets: "[[_snippets/2026-10-01-export-design]]"
---

# Export design

**Status:** Accepted
**Date:** 2026-10-01
**Authors:** Dana Whitfield
**Project:** [[my-project]]

---

## Context

Finance rekeys occupancy by hand. See [[ADR-0001-use-queue]] and the older [[2026-09-01-old-thing]].

## Proposed Design

A nightly job. [[_discussions/2026-10-01-export-design#D1|D1]] [[_snippets/2026-10-01-export-design#S1|[S1]]]

Details are in [[2026-10-05-export-design-retries]]. See also [[Missing Note]].

```
[[2026-09-01-old-thing]] in a code block is an example, not a link
```

## Implementation Plan

1. **Phase 1:** the query (~2 days)
2. **Phase 2:** the schedule

## Open Questions

- None.

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| 2026-10-01 | Draft | First version |
| 2026-10-03 | Accepted | Approved |
