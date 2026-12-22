---
tags:
  - status/accepted
  - type/ux-flow-stage
  - example
project: "[[sdp-instrumentation]]"
umbrella: "[[2026-11-04-supply-overview]]"
stage: 4
stage_name: Information architecture
status: Accepted
primary_role: "Implementation team member"
approved_by: "Simulated (worked example)"
approved_on: "2026-11-04"
---

# Stage 4, information architecture: The client's supply overview

**Status:** Accepted  
**Date:** 2026-11-04  
**Authors:** Claude (worked example)  
**Hub:** [[2026-11-04-supply-overview]]  
**Content:** [[2026-11-04-supply-overview-3-content]]

---

How the kept content is grouped, ordered and reached. Groups follow what the person is doing, not how the data is stored: a group is named for a question or a task, never for a table or an entity.

## Interview

| # | Question | Answer | Source |
|---|---|---|---|
| Q1 | When they come back to the overview mid-task, what should be where they left it? | The list, in the same order, with the item they just fixed gone. Fixes open in tabs so the list stays put. | `wb4-spec.md` (tabs, the overview always first); *assumed* |
| Q2 | Is the shell (explorer, search, tabs, navbar) open for change in this exercise? | No. It was settled in D22 and serves T6 well; this flow changes only what's inside the overview. | [[_discussions/2026-10-22-authoring-and-onboarding-flow#D22\|D22]] |
| Q3 | Where do people expect Coverage to live once it's off the landing page? | In the explorer, beside Systems and Primitives, and in search. | *assumed* |

## Organizing principle

The page answers three questions in order: where am I, what needs me, and what am I waiting for. It replaces an organization by the data model, in which the page walked systems, then primitives, then products (the supply strip), then every primitive at every system (the supply map). The data-model order told people how the platform is built; the question order tells them what to do next.

## Default view

The groups on the landing view, in order. Every Visible item from stage 3 sits in exactly one of them.

### G1

**Topic:** Where am I  
**Serves:** [[2026-11-04-supply-overview-2-tasks#T1|T1]]  
**Holds:** [[2026-11-04-supply-overview-3-content#Inventory|C1]]  
**Order and emphasis:** The page's title is the client's name, not "Supply overview". First, and small.

### G2

**Topic:** What needs you  
**Serves:** [[2026-11-04-supply-overview-2-tasks#T1|T1]], [[2026-11-04-supply-overview-2-tasks#T2|T2]]  
**Holds:** [[2026-11-04-supply-overview-3-content#Inventory|C2]], [[2026-11-04-supply-overview-3-content#Inventory|C3]], [[2026-11-04-supply-overview-3-content#Inventory|C4]], [[2026-11-04-supply-overview-3-content#Inventory|C5]], [[2026-11-04-supply-overview-3-content#Inventory|C6]], [[2026-11-04-supply-overview-3-content#Inventory|C7]], [[2026-11-04-supply-overview-3-content#Inventory|C8]], [[2026-11-04-supply-overview-3-content#Inventory|C9]]  
**Order and emphasis:** The body of the page. Each row reads marker, title, consequence, then its home and its action on the right. The action is the most prominent control on the page.

### G3

**Topic:** Waiting on others  
**Serves:** [[2026-11-04-supply-overview-2-tasks#T7|T7]]  
**Holds:** [[2026-11-04-supply-overview-3-content#Inventory|C10]]  
**Order and emphasis:** One line under the list: "2 waiting on others: 1 on D. Brandt, 1 on central." Muted; it's for chasing, not working.

### G4

**Topic:** Go to anything (the shell)  
**Serves:** [[2026-11-04-supply-overview-2-tasks#T6|T6]], [[2026-11-04-supply-overview-2-tasks#T2|T2]]  
**Holds:** [[2026-11-04-supply-overview-3-content#Inventory|C12]], [[2026-11-04-supply-overview-3-content#Inventory|C13]], [[2026-11-04-supply-overview-3-content#Inventory|C14]]  
**Order and emphasis:** Unchanged from workbench v4: explorer at the left, search in the bar, tabs across the top with the overview always first.

### G5

**Topic:** Is the next release ready (the navbar)  
**Serves:** [[2026-11-04-supply-overview-2-tasks#T3|T3]]  
**Holds:** [[2026-11-04-supply-overview-3-content#Inventory|C11]]  
**Order and emphasis:** Persistent on every page: "Next release · 7 changes · Rehearse". Not repeated in the page body.

## Navigation

The overview is the first tab and can't be closed. Every item's action opens its home in a new tab; closing the tab returns to the list. Secondary views are reached from the explorer, search, or a link inside a group, never from a tile.

```mermaid
flowchart LR
  O[Overview: G1 Where am I, G2 What needs you, G3 Waiting on others]
  O -- item action --> V5[Item's home, in a tab]
  O -- Every open item --> V1[Every open item]
  O -- Waiting on others --> V1
  N[Navbar: G5 Next release] --> V4[Next release]
  E[Explorer and search: G4] --> V2[Coverage]
  E --> V3[Usage › Products]
  E --> V6[Administration, and Register a system]
```

## Secondary views

Where the content that moved out of the default view lives, and how it's reached.

### V1

**Topic:** Every open item  
**Reached from:** G2's "Every open item (n)" link, and G3's line, which opens it filtered to waiting on others  
**Serves:** [[2026-11-04-supply-overview-2-tasks#T1|T1]], [[2026-11-04-supply-overview-2-tasks#T7|T7]]  
**Holds:** [[2026-11-04-supply-overview-3-content#Inventory|C16]], [[2026-11-04-supply-overview-3-content#Inventory|C18]]

### V2

**Topic:** Coverage  
**Reached from:** The explorer (beside Systems and Primitives) and search  
**Serves:** [[2026-11-04-supply-overview-2-tasks#T4|T4]]  
**Holds:** [[2026-11-04-supply-overview-3-content#Inventory|C19]]

### V3

**Topic:** Usage › Products  
**Reached from:** The explorer's foot  
**Serves:** [[2026-11-04-supply-overview-2-tasks#T9|T9]]  
**Holds:** [[2026-11-04-supply-overview-3-content#Inventory|C20]]

### V4

**Topic:** Next release  
**Reached from:** G5 in the navbar, and the client contact's approval request  
**Serves:** [[2026-11-04-supply-overview-2-tasks#T3|T3]], [[2026-11-04-supply-overview-2-tasks#T8|T8]]  
**Holds:** [[2026-11-04-supply-overview-3-content#Inventory|C22]]

### V5

**Topic:** An item's home (its system, mapping or primitive page)  
**Reached from:** The item's action in G2  
**Serves:** [[2026-11-04-supply-overview-2-tasks#T2|T2]]  
**Holds:** [[2026-11-04-supply-overview-3-content#Inventory|C15]], [[2026-11-04-supply-overview-3-content#Inventory|C17]]

### V6

**Topic:** Administration, and Register a system  
**Reached from:** The explorer's foot (collapsed) and the "+" on its Systems header; search  
**Serves:** [[2026-11-04-supply-overview-2-tasks#T5|T5]]  
**Holds:** [[2026-11-04-supply-overview-3-content#Inventory|C21]], [[2026-11-04-supply-overview-3-content#Inventory|C23]]

## Removed / deferred

Groupings, navigation items or views considered and dropped.

| Item | Decision | Reason | Revisit if |
|---|---|---|---|
| Systems, then primitives, then products as the page's sections | Removed | The data model's order; no task follows it ([[UX Principles#P7\|P7]]) | |
| The supply map below Needs you, on the same page | Removed; became V2 | Two answers to "what's wrong" on one page, and the map won the space | People open Coverage first on most visits |
| A row of tiles opening lists (as on central's fleet overview) | Removed | Central's pattern for many clients; one client's work fits one list | A client grows to dozens of systems |

## Assumptions & open questions

- [ ] **Assumption:** people will find Coverage in the explorer without a link from the overview. *How we'd find out:* ask a participant to answer "is self_measured_glucose supplied at Ambrio?" starting from the overview.
- [ ] **Question:** should the list be grouped by system when a client has many systems? Not for Thistlewood's three; revisit at scale.

## Gate

- [x] Every Visible item is in exactly one default-view group; no Removed item appears anywhere
- [x] Every group is named for a task or a question, not a data entity
- [x] Every secondary view says where it's reached from
- [x] The primary role's top tasks can start from the default view

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| 2026-11-04 | Draft | Initial version |
| 2026-11-04 | Proposed | At the gate |
| 2026-11-04 | Accepted | Simulated approval (worked example) |
