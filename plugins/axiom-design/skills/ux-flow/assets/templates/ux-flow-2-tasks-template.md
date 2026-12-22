---
tags:
  - status/draft
  - type/ux-flow-stage
project: "[[{project}]]"
umbrella: "[[YYYY-MM-DD-{slug}]]"
stage: 2
stage_name: Goals & tasks
status: Draft
primary_role: ""
approved_by: ""
approved_on: ""
---

# Stage 2, goals and tasks: [Feature title]

**Status:** Draft | Proposed | Accepted  
**Date:** YYYY-MM-DD  
**Authors:** [names]  
**Hub:** [[YYYY-MM-DD-{slug}]]  
**Roles:** [[YYYY-MM-DD-{slug}-1-roles]]

---

What each role is trying to get done. The top goal is the reason they come; tasks are what they do to reach it. Content in stage 3 has to link to a task here, so a task missing from this note means its content gets cut.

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

## R1: [role name] (primary)

**Role:** [[YYYY-MM-DD-{slug}-1-roles#R1|R1]]  
**Top goal:** [one sentence, without naming a screen or feature: "Know whether … and what to do next"]  
**Top tasks:** [the two or three tasks the default view is built around, e.g. T1, T2]

| Task | What they're doing | Frequency | Criticality | Notes |
|---|---|---|---|---|
| [[#T1\|T1]] | | Many times a day / Daily / Weekly / Monthly / Rarely | High / Medium / Low | [constraints such as "≤2 clicks from landing"] |

### T1

**Task:** [verb first, in the role's words]  
**Role:** [[YYYY-MM-DD-{slug}-1-roles#R1|R1]]  
**Done when:** [the observable end state]

## R2: [role name] (secondary)

Secondary roles' tasks are listed so the cutting rule can see them. The content that serves them goes to secondary views.

**Role:** [[YYYY-MM-DD-{slug}-1-roles#R2|R2]]  
**Top goal:** 

| Task | What they're doing | Frequency | Criticality | Notes |
|---|---|---|---|---|
| [[#T2\|T2]] | | | | |

### T2

**Task:**  
**Role:** [[YYYY-MM-DD-{slug}-1-roles#R2|R2]]  
**Done when:** 

## Removed / deferred

Tasks that aren't a person's (the system does them), belong to a role this feature doesn't serve, or are wishes rather than tasks.

| Item | Decision | Reason | Revisit if |
|---|---|---|---|
| | Removed / Merged into T# / Deferred | | |

## Assumptions & open questions

Only the guesses that would change a decision in this note if wrong. Interview answers that wouldn't stay in the Interview table.

- [ ] **Assumption:** *Confidence:* High / Medium / Low. *If wrong:* [what it would change: an item, a cut, a stage to reopen] *How we'd find out:* 
- [ ] **Question:** 

## Gate

- [ ] Every task has a frequency and a criticality
- [ ] Every task links to one role
- [ ] The primary role's top tasks are named, and the reviewer agrees they are the top ones
- [ ] No task names a screen, widget or feature; each says what the person gets done

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| YYYY-MM-DD | Draft | Initial version |
| | Proposed | (at the gate) |
| | Accepted | (approved by [name]) |
