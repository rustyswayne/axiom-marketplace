---
tags:
  - status/accepted
  - type/ux-flow-stage
  - example
project: "[[sdp-instrumentation]]"
umbrella: "[[2026-11-04-supply-overview]]"
stage: 3
stage_name: Content inventory
status: Proposed
primary_role: "Implementation team member"
approved_by: "Simulated (worked example)"
approved_on: "2026-11-04"
---

# Stage 3, content inventory: The client's supply overview

**Status:** Accepted  
**Date:** 2026-11-04  
**Authors:** Claude (worked example)  
**Hub:** [[2026-11-04-supply-overview]]  
**Tasks:** [[2026-11-04-supply-overview-2-tasks]]

---

Every piece of content or data anyone has asked for, each mapped to the task it serves. This is where the feature list gets cut. Nothing is left out of the inventory: something that's cut stays as a row marked Removed, so the reviewer sees what went and why.

**The cutting rule.** An item is visible by default only if it serves a primary-role task that is frequent or critical. An item that serves only secondary roles, or only rare tasks, moves to a secondary view. An item that serves no task is removed, unless someone names the task it serves, in which case that task goes into stage 2 first.

The inventory was taken from what's on the landing page today: the workbench v4 overview (`wb-views.js` `pOverview()`), the hub's client overview it replaced (`hub-views-2.js`), and the shell around both (`wb4-spec.md`, flow §6).

## Interview

| # | Question | Answer | Source |
|---|---|---|---|
| Q1 | Which item on today's page would someone fight to keep? | The supply map. It's the one picture of the whole client, and Alex asked for the attribute-coverage grid back. | [[_discussions/2026-10-22-authoring-and-onboarding-flow#D22\|D22]]; *assumed* that it's the most defended |
| Q2 | Does anything on the page exist only for the sessions? | Yes: the "The workbench." note, the "What changed" note, and the Prototype chip's "Demo as" menu. | `wb4-spec.md` ("prototype controls, not product") |
| Q3 | Is the upgrade banner needed on the landing page if the upgrade is also a Needs you item? | No; on this page it says the same thing twice. It stays on every other page, where it's the only signal. | *assumed*, from issue `i3` and flow §6 |
| Q4 | Must every verdict show its engine basis on the list itself? | The invariant is that a screen never decides; the basis has to be reachable, not printed on every row. | Vault `CLAUDE.md` best practice 6; *assumed* placement |
| Q5 | Do people use the watch list? | Unknown: it came with the v3 navigation and no session has used it. | *assumed* |

## Inventory

Links to content items land on this table; the alias (`C1`) names the row. Default view is `Visible`, `Secondary: [where]`, or `Removed`.

| ID | Content | Serves | Needed by | Default view | Notes |
|---|---|---|---|---|---|
| C1 | Client deployment name (Thistlewood) | [[2026-11-04-supply-overview-2-tasks#T1\|T1]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Visible | Answers "where am I" (D116) |
| C2 | Needs you list, one order, most urgent first | [[2026-11-04-supply-overview-2-tasks#T1\|T1]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Visible | The page's reason to exist |
| C3 | Item title in plain words | [[2026-11-04-supply-overview-2-tasks#T1\|T1]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Visible | "612 DM2-LOC diagnoses staged, not counted" |
| C4 | Item consequence downstream | [[2026-11-04-supply-overview-2-tasks#T1\|T1]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Visible | "Diabetes outreach undercounts patients at the clinics" |
| C5 | Item home: the system, mapping or primitive it lives on | [[2026-11-04-supply-overview-2-tasks#T2\|T2]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Visible | |
| C6 | Item action that opens the fix | [[2026-11-04-supply-overview-2-tasks#T2\|T2]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Visible | "Add a concept map entry" |
| C7 | Item marker: blocks a product now, or can wait | [[2026-11-04-supply-overview-2-tasks#T1\|T1]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Visible | One marker replaces urgency plus severity |
| C8 | Open-item count, with a link to every open item | [[2026-11-04-supply-overview-2-tasks#T1\|T1]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Visible | |
| C9 | Empty state: nothing needs you | [[2026-11-04-supply-overview-2-tasks#T1\|T1]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Visible | Must not look like a failed load |
| C10 | Count of items waiting on others (client contact, central) | [[2026-11-04-supply-overview-2-tasks#T7\|T7]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Visible | One line, not a card |
| C11 | Next release: staged changes and its step | [[2026-11-04-supply-overview-2-tasks#T3\|T3]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Visible | Already in the navbar on every page (D17) |
| C12 | Explorer, by system or by primitive | [[2026-11-04-supply-overview-2-tasks#T6\|T6]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Visible | Shell, unchanged |
| C13 | Search (Ctrl K) | [[2026-11-04-supply-overview-2-tasks#T6\|T6]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Visible | Shell, unchanged |
| C14 | Document tabs | [[2026-11-04-supply-overview-2-tasks#T2\|T2]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Visible | Shell; a fix opens in a tab so the list stays put |
| C15 | Item rows affected ("18,400 rows move") | [[2026-11-04-supply-overview-2-tasks#T2\|T2]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Secondary: item's home page | Decides how to fix, not which to fix |
| C16 | Item opened-on date | [[2026-11-04-supply-overview-2-tasks#T1\|T1]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Secondary: every open item | |
| C17 | Item's engine verdict and its basis | [[2026-11-04-supply-overview-2-tasks#T2\|T2]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Secondary: item's home page | Reachable in one click, per "a screen never decides" |
| C18 | List of items waiting on others | [[2026-11-04-supply-overview-2-tasks#T7\|T7]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Secondary: every open item, filtered | |
| C19 | Supply map: every primitive at every system | [[2026-11-04-supply-overview-2-tasks#T4\|T4]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]], [[2026-11-04-supply-overview-1-roles#R3\|R3]] | Secondary: Coverage | |
| C20 | Product readiness bars, a segment per required primitive | [[2026-11-04-supply-overview-2-tasks#T9\|T9]] | [[2026-11-04-supply-overview-1-roles#R3\|R3]] | Secondary: Usage › Products | |
| C21 | Register a system | [[2026-11-04-supply-overview-2-tasks#T5\|T5]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Secondary: explorer's Systems header and search | |
| C22 | Release approval, for the client contact | [[2026-11-04-supply-overview-2-tasks#T8\|T8]] | [[2026-11-04-supply-overview-1-roles#R2\|R2]] | Secondary: next release page | |
| C23 | Administration: system types, primitive definitions, transforms, product definitions, releases | [[2026-11-04-supply-overview-2-tasks#T5\|T5]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Secondary: explorer's foot, collapsed | |
| C24 | Upgrade or release banner | [[2026-11-04-supply-overview-2-tasks#T3\|T3]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Removed | From this page only |
| C25 | Supply strip: systems → primitives → products, with health counts | [[2026-11-04-supply-overview-2-tasks#T4\|T4]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Removed | |
| C26 | Proposals card | [[2026-11-04-supply-overview-2-tasks#T7\|T7]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] | Removed | Merged into C10 |
| C27 | Subtitle counts ("3 systems, 14 primitives, 31 mappings") | | | Removed | |
| C28 | Watch list | | | Removed | |
| C29 | Prototype notes ("The workbench.", "What changed") | | | Removed | |
| C31 | Fleet health tile | | | Visible | |
| C32 | Approve button | [[2026-11-04-supply-overview-2-tasks#T8\|T8]] | | Visible | |
| C30 | Prototype chip, "Demo as" | | | Removed | |

## Not linked to a task

Items here were asked for but serve no listed task. Each is removed unless someone names its task by the gate.

| ID | Content | Asked for by | Decision |
|---|---|---|---|
| C27 | Subtitle counts | Workbench v4 | Removed: nobody acts on a count of mappings |
| C28 | Watch list | Workbench v3 navigation | Removed: no task names following an item; T7's count covers what's waiting |
| C29 | Prototype notes | Each pass, for the sessions | Removed: they serve the audience, not a user |
| C30 | "Demo as" chip | The prototype | Removed: a prototype control |

## Simplification

| | Count |
|---|---|
| Inventoried | 30 |
| Visible by default | 14 (8 of them parts of the Needs you list; 3 the unchanged shell) |
| Moved to a secondary view | 9 |
| Removed | 7 |

## Removed / deferred

Every item that isn't Visible, with its reason.

| Item | Decision | Reason | Revisit if |
|---|---|---|---|
| C15 Item rows affected | Moved to secondary view (item's home) | Helps decide how to fix, not which item is next; the ranking already uses it | People pick items by size in sessions |
| C16 Item opened-on date | Moved to secondary view (every open item) | Age doesn't decide the next item; the ranking does | Items go stale unnoticed |
| C17 Engine verdict and basis | Moved to secondary view (item's home) | Must be reachable, not on every row; the home page shows the verdict where it's acted on | Participants distrust the list's order |
| C18 Items waiting on others, listed | Moved to secondary view (every open item, filtered) | The count (C10) is enough to know to chase; the list is one click away | Chasing becomes daily work |
| C19 Supply map | Moved to secondary view (Coverage) | Answers T4, a weekly question usually asked by someone else; every cell that needs attention is already a Needs you item; it pushed Needs you's lower items below the fold | The implementation team starts its day from the map, not the list |
| C20 Product readiness bars | Moved to secondary view (Usage › Products) | Serves the product team (R3), not the primary role; already moved in wb4 | A product is the unit the implementation team plans by |
| C21 Register a system | Moved to secondary view (explorer, search) | A monthly task shouldn't be the page's primary button; the primary action is the top item's fix | Onboarding brings several systems a week |
| C22 Release approval | Moved to secondary view (next release page) | The client contact's task, on the release's own page | |
| C23 Administration | Moved to secondary view (explorer's foot, collapsed) | Catalog pages, rarely visited from here | |
| C24 Upgrade or release banner | Removed from this page | The upgrade is already a Needs you item here; the banner says it twice. It stays on every other page | The banner carries something the item doesn't |
| C25 Supply strip | Removed | Restates Needs you's counts in the data model's order (systems, primitives, products); no task needs that order | A task needs health by layer |
| C26 Proposals card | Removed, merged into C10 | Open proposals are items waiting on central | |
| C27 Subtitle counts | Removed | No task | |
| C29 Prototype notes | Removed | Serve the session audience; move to the session handout | |
| C30 "Demo as" chip | Removed | Prototype control | |

## Assumptions & open questions

- [ ] **Assumption:** the implementation team decides what to work on from Needs you, not from the supply map. This is the cut most likely to be disputed. *How we'd find out:* in the fourth session, ask "what would you do first?" on a page without the map, and see whether anyone looks for it.
- [ ] **Assumption:** one marker (blocks a product now, or can wait) is enough to rank by. *How we'd find out:* ask the participants to order five real items and compare with the engine's order.
- [ ] **Question:** should the watch list come back as "items I staged", so T7's list includes my own pending changes? Needs a named task first.

## Gate

- [x] Every item links to at least one task, or sits under Not linked to a task with a decision
- [x] Every Visible item serves a primary-role task that is frequent or critical
- [x] Every item that isn't Visible appears under Removed / deferred with a reason
- [x] The reviewer has read the Removed list and would defend it to whoever asked for those items

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| 2026-11-04 | Draft | Initial version |
| 2026-11-04 | Proposed | At the gate |
| 2026-11-04 | Accepted | Simulated approval (worked example) |
