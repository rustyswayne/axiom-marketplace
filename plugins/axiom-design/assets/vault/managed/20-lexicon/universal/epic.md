---
type: term
schema: "2.5.0"
status: accepted
summary: A group of changes toward one goal under one design. Its note lives in 55-changes/, and its status follows its changes.
scope: universal
context: work
aliases: []
avoid: []
created: 2026-12-02
---

# epic

**Means:** A group of changes toward one goal, under one design. Its note names the design in `parent` and lists its changes in the order they merge. Each change names it in `epic`. Its status follows theirs; nobody sets it by hand. It is optional: a change may stand alone.

**Not:** A design. A design is the thinking; an epic is one goal of the work it leads to. A second goal is a second epic, and often a second design.

**Example:** A design that needs a new report column, then a new export, then the old export removed, each merged alone, has one epic of three changes.
