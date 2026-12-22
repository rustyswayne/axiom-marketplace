---
tags:
  - status/draft
  - type/ux-flow-stage
project: "[[{project}]]"
umbrella: "[[YYYY-MM-DD-{slug}]]"
stage: 4
stage_name: Information architecture
status: Draft
primary_role: ""
approved_by: ""
approved_on: ""
---

# Stage 4, information architecture: [Feature title]

**Status:** Draft | Proposed | Accepted  
**Date:** YYYY-MM-DD  
**Authors:** [names]  
**Hub:** [[YYYY-MM-DD-{slug}]]  
**Content:** [[YYYY-MM-DD-{slug}-3-content]]

---

How the kept content is grouped, ordered and reached. Groups follow what the person is doing, not how the data is stored: a group is named for a question or a task, never for a table or an entity.

## Review this

Filled in when the stage is proposed, so a reviewer opening this note knows where to look first. Keep it to these four lines.

- **Decided:** [the stage's main decision in one sentence]
- **Most likely to be disputed:** [the one or two cuts or choices someone will push back on, with IDs]
- **Would change a decision if wrong:** [the Low-confidence assumptions below that matter most]
- **Your call:** [judgment calls, and any cut that rests on a candidate principle]

## Interview

| # | Question | Answer | Source | Confidence |
|---|---|---|---|---|
| Q1 | | | [name, date] or *assumed* | High / Medium / Low |

## Organizing principle

[One paragraph: the task-based logic for the grouping and order, and the data-model grouping it replaces, e.g. "by what needs a decision today, not by system, primitive and product".]

## Default view

The groups on the landing view, in order. Every Visible item from stage 3 sits in exactly one of them.

### G1

**Topic:** [the group's name, as the person would say it]  
**Serves:** [[YYYY-MM-DD-{slug}-2-tasks#T1|T1]]  
**Holds:** [[YYYY-MM-DD-{slug}-3-content#Inventory|C1]]  
**Order and emphasis:** [why it's here, and what's most prominent within it]

## Navigation

[Where the default view sits, where each secondary view hangs off it, how a person gets back, and what's persistent across views. A Mermaid diagram if it helps.]

## Secondary views

Where the content that moved out of the default view lives, and how it's reached.

### V1

**Topic:**  
**Reached from:** [G#, or a navigation item]  
**Serves:** [[YYYY-MM-DD-{slug}-2-tasks#T2|T2]]  
**Holds:** [[YYYY-MM-DD-{slug}-3-content#Inventory|C2]]

## Removed / deferred

Groupings, navigation items or views considered and dropped.

| Item | Decision | Reason | Revisit if |
|---|---|---|---|
| | | | |

## Assumptions & open questions

Only the guesses that would change a decision in this note if wrong. Interview answers that wouldn't stay in the Interview table.

- [ ] **Assumption:** *Confidence:* High / Medium / Low. *If wrong:* [what it would change: an item, a cut, a stage to reopen] *How we'd find out:* 
- [ ] **Question:** 

## Gate

- [ ] Every Visible item is in exactly one default-view group; no Removed item appears anywhere
- [ ] Every group is named for a task or a question, not a data entity
- [ ] Every secondary view says where it's reached from
- [ ] The primary role's top tasks can start from the default view

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| YYYY-MM-DD | Draft | Initial version |
| | Proposed | (at the gate) |
| | Accepted | (approved by [name]) |
