---
tags: [status/accepted, type/adr]
---

# ADR-001: Exports use the integration queue

**Status:** Accepted
**Date:** 2026-10-03

## Context

Other teams' databases are not ours to write to.

## Decision

Every export goes through the integration queue.
