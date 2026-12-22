---
tags:
  - status/accepted
  - type/ux-flow-hub
  - example
project: "[[sdp-instrumentation]]"
status: Accepted
current_stage: 6
primary_role: "Implementation team member"
related_design: "[[2026-10-22-authoring-and-onboarding-flow]]"
ux: "[[_ux/2026-10-22-authoring-and-onboarding-flow]]"
---

# UX flow: The client's supply overview

**Status:** Accepted  
**Date:** 2026-11-04  
**Authors:** Claude (worked example for Alex Kim)  
**Project:** [[sdp-instrumentation]]  
**Primary role:** Implementation team member

---

The hub for one feature's UX flow. Six stage notes hang off it, each approved by a person before the next one starts. How the process works is in [[UX Flow Process Guide]]. Visual design starts from the stage 6 brief, never from this page's feature idea.

**This is the process's worked example.** It runs the six stages on a real page, the landing page of the client's view of record ([[_ux/2026-10-22-authoring-and-onboarding-flow#Data Supply Hub|Data Supply Hub Workbench v4]]). Claude answered its own interview questions, from the vault where a source exists and labeled *assumed* where none does, and **every approval is simulated**: nobody has reviewed these notes. Treat the conclusions as a demonstration of the method, not as decisions about the workbench.

## The feature idea

The landing page a person sees when they open a client's workbench, today titled "Supply overview". Over passes 1 to 5 and two navigation rethinks it has collected product readiness bars, a supply strip, the Needs you list, a supply map of every primitive at every system, a proposals card, a Register a system button, counts in its subtitle and prototype notes, inside a shell with an explorer, a watch list, tabs, search, a next-release count and an upgrade banner. The technical manager's concern about complexity ([[_discussions/2026-10-11-ux-led-prototype#D128|D128]]) is the reason to run this: what does the page have to show, and for whom?

## Inputs

- [[2026-10-22-authoring-and-onboarding-flow]] §1 (who acts), §5 (the flow) and §6 (the navigation shell)
- [[_ux/2026-10-22-authoring-and-onboarding-flow]], Data Supply Hub, and its flow table (U1 "the shell")
- [[_discussions/2026-10-22-authoring-and-onboarding-flow#D17|D17]] (next release visible), [[_discussions/2026-10-22-authoring-and-onboarding-flow#D20|D20]] (central's fleet view), [[_discussions/2026-10-22-authoring-and-onboarding-flow#D22|D22]] (workbench is the client's view)
- `design-prototypes/data-supply-hub/specs/wb4-spec.md` and `source/wb-views.js` `pOverview()`; the hub's earlier overview in `source/hub-views-2.js`
- The Source Relabeler's [[2026-09-11-workflows]], for its rule that an empty queue must not look like a failed one

## Stages

| # | Stage | Note | Status | Approved by | Approved on |
|---|---|---|---|---|---|
| 1 | Roles & personas | [[2026-11-04-supply-overview-1-roles]] | Accepted | Simulated | 2026-11-04 |
| 2 | Goals & tasks | [[2026-11-04-supply-overview-2-tasks]] | Accepted | Simulated | 2026-11-04 |
| 3 | Content inventory | [[2026-11-04-supply-overview-3-content]] | Accepted | Simulated | 2026-11-04 |
| 4 | Information architecture | [[2026-11-04-supply-overview-4-ia]] | Accepted | Simulated | 2026-11-04 |
| 5 | User flows | [[2026-11-04-supply-overview-5-flows]] | Accepted | Simulated | 2026-11-04 |
| 6 | Design brief | [[2026-11-04-supply-overview-6-brief]] | Accepted | Simulated | 2026-11-04 |

![[UX Flow Status.base#This feature]]

## Simplification so far

| Stage | Kept | Moved to a secondary view | Removed or deferred |
|---|---|---|---|
| 1 Roles | 1 primary role | 2 secondary roles (client contact, product team) | 2 (central content, the session audience) |
| 2 Tasks | 7 primary-role tasks, 3 of them top | 2 secondary-role tasks | 3 |
| 3 Content | 14 of 30 items visible by default, 8 of them parts of one list | 9 | 7 |
| 4 IA | 5 default groups (3 of them the existing shell) | 6 secondary views | 3 groupings |
| 5 Flows | 2 flows for 3 top tasks | | 3 flows |

**What changed on the page.** The supply map, the supply strip, product readiness, the proposals card, the Register a system button, the subtitle counts and the prototype notes leave the landing page. What's left is the client's name, one ranked list of what needs you with its fix one click away, one line saying what's waiting on others, and the shell as it is.

## Trace check

The latest result of `trace_check.py` on this folder, pasted at each gate with its date.

```text
2026-11-04: see the stage 6 note's Gate section for the final run.
```

## Assumptions & open questions

- [ ] **Assumption:** the implementation team uses the workbench daily during onboarding and weekly after go-live. Nobody has watched them use it. *How we'd find out:* the fourth session, and the first real onboarding.
- [ ] **Question:** does the overview change between onboarding and operating? This example designs one page for both; see [[2026-11-04-supply-overview-5-flows#Assumptions & open questions|stage 5]].

## Removed / deferred

Nothing was cut from the feature idea before stage 1.

| Item | Decision | Reason | Revisit if |
|---|---|---|---|
| | | | |

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| 2026-11-04 | Draft | Hub created |
| 2026-11-04 | Accepted | Stage 6 brief accepted (simulated; worked example) |
