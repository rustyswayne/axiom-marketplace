---
tags:
  - status/draft
  - type/ux-flow-stage
project: "[[{project}]]"
umbrella: "[[YYYY-MM-DD-{slug}]]"
stage: 6
stage_name: Design brief
status: Draft
primary_role: ""
approved_by: ""
approved_on: ""
---

# Stage 6, design brief: [Feature title]

**Status:** Draft | Proposed | Accepted  
**Date:** YYYY-MM-DD  
**Authors:** [names]  
**Hub:** [[YYYY-MM-DD-{slug}]]  
**Built on:** [[YYYY-MM-DD-{slug}-1-roles|roles]], [[YYYY-MM-DD-{slug}-2-tasks|tasks]], [[YYYY-MM-DD-{slug}-3-content|content]], [[YYYY-MM-DD-{slug}-4-ia|IA]], [[YYYY-MM-DD-{slug}-5-flows|flows]]

---

The handoff to visual design. It says what the screens must do and for whom, and nothing it asks for is new: every element traces back to a content item, a task and the primary role. If visual design needs something that isn't here, it comes back through stage 3, not straight onto the screen.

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

## The assignment

[One paragraph: the screen or screens, the primary role, the top goal, and what success looks like for them.]

## Who it's for

**Primary:** [[YYYY-MM-DD-{slug}-1-roles#R1|R1]] [name]: [context of use in one line]  
**Not optimized for:** [[YYYY-MM-DD-{slug}-1-roles#R2|R2]] [name], served in [V#]

## Principles

**Product principles this brief relies on:** [each one as `[[UX Principles#P1|P1]]` and its name, with where it decided something, e.g. the C# cut; or "none"]

**For this feature:** at most five, each specific to this screen and traced to a finding in stages 1 to 5. A principle that would apply to other screens goes under Beyond this feature instead, not here as well.

1. [Principle] ([[YYYY-MM-DD-{slug}-2-tasks#T1|T1]])

## Default view

In order of emphasis. Every row traces to a content item, a group, a task and a role.

| ID | Element | Shows | Group | Serves | Role |
|---|---|---|---|---|---|
| B1 | | [[YYYY-MM-DD-{slug}-3-content#Inventory\|C1]] | [[YYYY-MM-DD-{slug}-4-ia#G1\|G1]] | [[YYYY-MM-DD-{slug}-2-tasks#T1\|T1]] | [[YYYY-MM-DD-{slug}-1-roles#R1\|R1]] |

## Secondary views

| ID | View | Reached from | Shows | Serves |
|---|---|---|---|---|
| B# | [[YYYY-MM-DD-{slug}-4-ia#V1\|V1]] | | [[YYYY-MM-DD-{slug}-3-content#Inventory\|C2]] | [[YYYY-MM-DD-{slug}-2-tasks#T2\|T2]] |

## Flows the design must support

- [[YYYY-MM-DD-{slug}-5-flows#F1|F1]] [name]: [click budget]

## States

The empty, error and loading states from stage 5 that the design has to draw.

| State | Where | What it says | What it offers |
|---|---|---|---|
| | | | |

## Constraints

[Click budgets, words to use and avoid, invariants the screens inherit (for example, "a screen shows, collects and emits; it never decides"), accessibility, fidelity.]

## Do not show

The things a designer will be tempted to add back, each with the stage that cut it.

- [item] (stage 3, C#)

## Removed / deferred

One line per stage, linking to the stage's own table, which holds the reasons. List in full only what was cut while writing the brief. The designer's list is Do not show, above.

- **Stage 1:** [n roles removed: names] ([[YYYY-MM-DD-{slug}-1-roles#Removed / deferred|reasons]])
- **Stage 2:** 
- **Stage 3:** [n moved, n merged, n removed] ([[YYYY-MM-DD-{slug}-3-content#Removed / deferred|reasons]])
- **Stage 4:** 
- **Stage 5:** 

| Cut while writing the brief | Decision | Reason | Revisit if |
|---|---|---|---|
| | | | |

## Handoff

[The `_ux/` companion entry this brief creates, e.g. [[_ux/YYYY-MM-DD-{slug}#U1|U1]], and its Claude Design planning prompt. The prompt is written from this brief: the assignment, the default view's elements in order, the flows, the states and the Do not show list.]

**Design system:** [the system and project the screens use, e.g. its Claude Design or Figma name; name its components rather than describing them]

```text
[Claude Design planning prompt]
```

## Assumptions & open questions

Carried forward from earlier stages: only the ones that would change this brief if wrong, Low confidence first.

- [ ] **Assumption:** *Confidence:* High / Medium / Low. *If wrong:* [what it would change] (stage #)

## Beyond this feature

Decisions made here that would apply to other screens. Each one is either proposed as a candidate principle in [[UX Principles]] (an edit to that note, so ask first) or kept local, with the reason.

| Decision | Where it came from | Proposed as | Why |
|---|---|---|---|
| | | Candidate P# / Kept local | |

## Gate

- [ ] Every default-view element traces to a content item, a group, a task and the primary role
- [ ] No element shows content that stage 3 removed or moved to a secondary view
- [ ] Every primary-role top task has a flow listed here
- [ ] Do not show and Removed / deferred are complete enough that a designer knows what not to add back
- [ ] Every decision that applies beyond this feature is listed under Beyond this feature
- [ ] Trace check is clean (the result is in the hub's Trace check section)

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| YYYY-MM-DD | Draft | Initial version |
| | Proposed | (at the gate) |
| | Accepted | (approved by [name]; handed to visual design) |
