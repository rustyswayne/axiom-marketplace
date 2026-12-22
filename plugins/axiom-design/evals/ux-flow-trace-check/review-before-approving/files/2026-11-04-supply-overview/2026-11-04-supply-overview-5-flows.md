---
tags:
  - status/accepted
  - type/ux-flow-stage
  - example
project: "[[sdp-instrumentation]]"
umbrella: "[[2026-11-04-supply-overview]]"
stage: 5
stage_name: User flows
status: Accepted
primary_role: "Implementation team member"
approved_by: "Simulated (worked example)"
approved_on: "2026-11-04"
---

# Stage 5, user flows: The client's supply overview

**Status:** Accepted  
**Date:** 2026-11-04  
**Authors:** Claude (worked example)  
**Hub:** [[2026-11-04-supply-overview]]  
**IA:** [[2026-11-04-supply-overview-4-ia]]

---

The key flows for the primary role's top tasks: each step, each decision the person makes, and what they see when something is empty or goes wrong. A flow walks the IA from stage 4; a step that needs content the IA doesn't have is a finding, not something to add quietly.

## Interview

| # | Question | Answer | Source |
|---|---|---|---|
| Q1 | What does "nothing needs you" have to say so it isn't mistaken for a failure? | That it checked, when, and that every primitive an enabled product reads is supplied. | Source Relabeler [[2026-09-11-workflows]] ("nothing to decide" must not look like a failed load) |
| Q2 | Can an item's action be one the person isn't allowed to take? | Yes: a setting locked by central. The item still shows, with the lock's owner and the routes open instead. | Flow §5 ("a lock sits where its setting is applied") |
| Q3 | What holds a release besides open items? | A failed rehearsal, or approval not yet asked for. Both should appear where the person already looks. | Flow §5 step 7; *assumed* for rehearsal failure |

## F1

**Topic:** Work the next item  
**Task:** [[2026-11-04-supply-overview-2-tasks#T1|T1]], [[2026-11-04-supply-overview-2-tasks#T2|T2]]  
**Role:** [[2026-11-04-supply-overview-1-roles#R1|R1]]  
**Starts:** Opening the workbench, or returning to the overview tab between pieces of work.  
**Ends:** On the item's home with the fixing action in front of them (T2's done-when); back on the list, the item is gone.  
**Click budget:** T2 allows one click from the item; this flow uses one.

**Steps:**

1. They see the client's name, so they know where they are (in [[2026-11-04-supply-overview-4-ia#G1|G1]], using [[2026-11-04-supply-overview-3-content#Inventory|C1]]).
2. They read the top of Needs you: marker, title and consequence for each item (in [[2026-11-04-supply-overview-4-ia#G2|G2]], using [[2026-11-04-supply-overview-3-content#Inventory|C2]], [[2026-11-04-supply-overview-3-content#Inventory|C3]], [[2026-11-04-supply-overview-3-content#Inventory|C4]], [[2026-11-04-supply-overview-3-content#Inventory|C7]]).
3. They press the first item's action, which names the fix: "Add a concept map entry" (using [[2026-11-04-supply-overview-3-content#Inventory|C5]], [[2026-11-04-supply-overview-3-content#Inventory|C6]]).
4. The item's home opens in a new tab, with the action ready and the engine's verdict and its basis shown there (in [[2026-11-04-supply-overview-4-ia#V5|V5]], using [[2026-11-04-supply-overview-3-content#Inventory|C14]], [[2026-11-04-supply-overview-3-content#Inventory|C17]]).
5. When the fix is saved and staged, they return to the overview tab; the item is gone and the count has dropped (using [[2026-11-04-supply-overview-3-content#Inventory|C8]]).

**Decision points:**

- Is the top item the one to do now? Usually yes, because the list's order is the engine's. If not, they pick another item; the order isn't theirs to change.
- Is it theirs to fix? If it's waiting on someone else, it isn't in the list at all: it's counted in Waiting on others ([[2026-11-04-supply-overview-4-ia#G3|G3]]).

```mermaid
flowchart TD
  A[Open the overview] --> B[Read the top of Needs you]
  B --> C{Anything listed?}
  C -- no --> E[Nothing needs you: checked at 09:40]
  C -- yes --> D{Do the top item now?}
  D -- yes --> F[Press its action]
  D -- no --> G[Press another item's action]
  F --> H[Item's home opens in a tab]
  G --> H
  H --> I{Action allowed here?}
  I -- yes --> J[Fix, save, staged in next release]
  I -- "no: locked by central" --> K[Lock's owner, reason and routes]
  J --> L[Back to the overview: item gone]
```

**Error & empty states:**

| State | What the person sees | What they can do next |
|---|---|---|
| Nothing to do (empty) | "Nothing needs you at Thistlewood. Every primitive an enabled product reads is supplied. Checked 09:40." | Open Coverage (V2) or Every open item (V1) from the explorer |
| Issues couldn't be loaded | "Couldn't check what needs you. Last checked 08:15." The previous list stays, marked stale; never an empty list. | Retry |
| Item's action is locked by central | The item shows normally; its home shows "Locked by central", the owner, the reason and the routes open instead | Take a route: a set entry, or a proposal to central |
| Item fixed by someone else meanwhile | The tab says "Already resolved by J. Alvarez at 10:02" | Close the tab; the list has already dropped it |

## Removed / deferred

Flows, steps or branches considered and dropped: secondary-role flows, rare paths, steps a default or the system can take instead.

| Item | Decision | Reason | Revisit if |
|---|---|---|---|
| Register a system from the overview | Deferred to the explorer's flow | T5 is monthly and isn't a top task; the wizard's own flow is U2 in the UX companion | Onboarding phases bring several systems a week |
| Spot-check coverage | Deferred | T4 isn't a top task; it belongs to Coverage (V2) | |
| Approve the release (client contact) | Deferred to the release page's own UX flow | R2's task, on V4 | |

## Assumptions & open questions

- [ ] **Assumption:** the list's order is good enough that people work top-down. *How we'd find out:* watch whether participants skip the top item, and ask why.
- [ ] **Question:** should the overview change after go-live, when the work shifts to holds, drift and suggestions? This flow treats both phases as one list.
- [ ] **Question:** how stale is too stale for the issue list? The flow shows the last-checked time but doesn't set a limit.

## Gate

- [x] Every primary-role top task has a flow
- [x] Every flow fits its task's click budget, or says why it can't
- [x] Every flow has its empty and error states, and none of them is a dead end
- [x] Every step uses only content and groups from stages 3 and 4, or the gap is listed as an open question

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| 2026-11-04 | Draft | Initial version |
| 2026-11-04 | Proposed | At the gate |
| 2026-11-04 | Accepted | Simulated approval (worked example) |
