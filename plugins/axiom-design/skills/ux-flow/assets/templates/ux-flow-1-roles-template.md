---
tags:
  - status/draft
  - type/ux-flow-stage
project: "[[{project}]]"
umbrella: "[[YYYY-MM-DD-{slug}]]"
stage: 1
stage_name: Roles & personas
status: Draft
primary_role: ""
approved_by: ""
approved_on: ""
---

# Stage 1, roles and personas: [Feature title]

**Status:** Draft | Proposed | Accepted  
**Date:** YYYY-MM-DD  
**Authors:** [names]  
**Hub:** [[YYYY-MM-DD-{slug}]]  
**Primary role:** [R1's name]

---

Who uses this feature, in what context, and the one role its default view is built for. Every later stage links back to a role here. A role that isn't primary still matters; it just doesn't get to shape the default view.

## Review this

Filled in when the stage is proposed, so a reviewer opening this note knows where to look first. Keep it to these four lines.

- **Decided:** [the stage's main decision in one sentence]
- **Most likely to be disputed:** [the one or two cuts or choices someone will push back on, with IDs]
- **Would change a decision if wrong:** [the Low-confidence assumptions below that matter most]
- **Your call:** [judgment calls, and any cut that rests on a candidate principle]

## Interview

Asked before drafting: at most five questions, each aimed at a priority the team knows but hasn't written down. An answer marked *assumed* is a guess until someone confirms it; rate it Low. It goes under Assumptions & open questions only if being wrong would change a decision here.

| # | Question | Answer | Source | Confidence |
|---|---|---|---|---|
| Q1 | | | [name, date] or *assumed* | High / Medium / Low |

## Primary role

### R1

**Role:** [the name the team uses]  
**Priority:** Primary  
**Who they are:** [job, team, what they're responsible for]  
**Context of use:** [time pressure; expertise with this domain and this tool; environment: device, screen, interruptions, where they are; how often they come here]  
**What they arrive wanting to know:** [one or two questions, in their words]  
**Why this role is primary:** [frequency, consequence of failure, who the feature exists for]  
**Evidence:** [sessions, interviews, tickets, links; or *assumed*]

## Secondary roles

Do not optimize the default view for these roles. Each one is served somewhere else: a secondary view, a link, a report, another product.

### R2

**Role:**  
**Priority:** Secondary  
**Context of use:**  
**What they need from this feature:**  
**Where they're served instead:** [secondary view, other screen, export, not at all]  
**Why not primary:**  
**Evidence:**

## Removed / deferred

Roles someone proposed that this feature won't serve, or that were merged into another.

| Item | Decision | Reason | Revisit if |
|---|---|---|---|
| | Removed / Merged into R# / Deferred | | |

## Assumptions & open questions

Only the guesses that would change a decision in this note if wrong. Interview answers that wouldn't stay in the Interview table.

- [ ] **Assumption:** [the guess] *Confidence:* High / Medium / Low. *If wrong:* [what it would change: an item, a cut, a stage to reopen] *How we'd find out:* [who to ask, what to watch]
- [ ] **Question:** 

## Gate

The reviewer checks these before setting the status to Accepted.

- [ ] Exactly one primary role, and the reviewer agrees with it
- [ ] Every secondary role says where it's served instead
- [ ] The primary role's context of use is concrete: time pressure, expertise, environment
- [ ] Every assumed interview answer is labeled and listed above

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| YYYY-MM-DD | Draft | Initial version |
| | Proposed | (at the gate) |
| | Accepted | (approved by [name]) |
