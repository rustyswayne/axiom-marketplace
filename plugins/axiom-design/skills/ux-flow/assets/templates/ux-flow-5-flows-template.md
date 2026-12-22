---
tags:
  - status/draft
  - type/ux-flow-stage
project: "[[{project}]]"
umbrella: "[[YYYY-MM-DD-{slug}]]"
stage: 5
stage_name: User flows
status: Draft
primary_role: ""
approved_by: ""
approved_on: ""
---

# Stage 5, user flows: [Feature title]

**Status:** Draft | Proposed | Accepted  
**Date:** YYYY-MM-DD  
**Authors:** [names]  
**Hub:** [[YYYY-MM-DD-{slug}]]  
**IA:** [[YYYY-MM-DD-{slug}-4-ia]]

---

The key flows for the primary role's top tasks: each step, each decision the person makes, and what they see when something is empty or goes wrong. A flow walks the IA from stage 4; a step that needs content the IA doesn't have is a finding, not something to add quietly.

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

## F1

**Topic:** [flow name]  
**Task:** [[YYYY-MM-DD-{slug}-2-tasks#T1|T1]]  
**Role:** [[YYYY-MM-DD-{slug}-1-roles#R1|R1]]  
**Starts:** [trigger, and where the person is]  
**Ends:** [T1's done-when]  
**Click budget:** [the task's constraint, and what this flow uses]

**Steps:**

1. [What the person does or sees] (in [[YYYY-MM-DD-{slug}-4-ia#G1|G1]], using [[YYYY-MM-DD-{slug}-3-content#Inventory|C1]])
2. 

**Decision points:**

- [What they decide, on what information, and where each answer goes]

```mermaid
flowchart TD
  A[Start] --> B{Decision}
  B -- yes --> C[Step]
  B -- no --> D[Step]
```

**Error & empty states:**

| State | What the person sees | What they can do next |
|---|---|---|
| Nothing to do (empty) | | |
| Data not loaded or stale | | |
| Not allowed (role or permission) | | |

**State matrix:** (optional; use it when more than three conditions change what the screen shows)

| If | The person sees | And can | New or changed |
|---|---|---|---|
| | | | |

## Removed / deferred

Flows, steps or branches considered and dropped: secondary-role flows, rare paths, steps a default or the system can take instead.

| Item | Decision | Reason | Revisit if |
|---|---|---|---|
| | | | |

## Assumptions & open questions

Only the guesses that would change a decision in this note if wrong. Interview answers that wouldn't stay in the Interview table.

- [ ] **Assumption:** *Confidence:* High / Medium / Low. *If wrong:* [what it would change: an item, a cut, a stage to reopen] *How we'd find out:* 
- [ ] **Question:** 

## Gate

- [ ] Every primary-role top task has a flow
- [ ] Every flow fits its task's click budget, or says why it can't
- [ ] Every flow has its empty and error states, and none of them is a dead end
- [ ] Every step uses only content and groups from stages 3 and 4, or the gap is listed as an open question
- [ ] Whoever will test the screens (QA, or the session facilitator) has read the states and found none missing

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| YYYY-MM-DD | Draft | Initial version |
| | Proposed | (at the gate) |
| | Accepted | (approved by [name]) |
