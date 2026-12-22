---
tags:
  - status/accepted
  - type/ux-flow-stage
  - example
project: "[[sdp-instrumentation]]"
umbrella: "[[2026-11-04-supply-overview]]"
stage: 6
stage_name: Design brief
status: Accepted
primary_role: "Implementation team member"
approved_by: "Simulated (worked example)"
approved_on: "2026-11-04"
---

# Stage 6, design brief: The client's supply overview

**Status:** Accepted  
**Date:** 2026-11-04  
**Authors:** Claude (worked example)  
**Hub:** [[2026-11-04-supply-overview]]  
**Built on:** [[2026-11-04-supply-overview-1-roles|roles]], [[2026-11-04-supply-overview-2-tasks|tasks]], [[2026-11-04-supply-overview-3-content|content]], [[2026-11-04-supply-overview-4-ia|IA]], [[2026-11-04-supply-overview-5-flows|flows]]

---

The handoff to visual design. It says what the screens must do and for whom, and nothing it asks for is new: every element traces back to a content item, a task and the primary role. If visual design needs something that isn't here, it comes back through stage 3, not straight onto the screen.

## Interview

| # | Question | Answer | Source |
|---|---|---|---|
| Q1 | Should the brief go to the existing Claude Design project, or a new one? | The existing project, as a pass on Workbench v4's overview, so the shell and data stay the same. | `design-prototypes/data-supply-hub/README.md`; *assumed* |
| Q2 | Fidelity, and how many alternatives? | Low fidelity; one layout, because the IA isn't contested. A second only if the fourth session disputes cutting the supply map. | Vault `CLAUDE.md` best practice 6 |

## The assignment

Redesign the landing page of a client's workbench for the implementation team member working at that client. They arrive wanting to know what needs them and leave on the page where they fix it. The page shows the client's name, one ranked list of what needs them with each item's fix one click away, and one line saying what's waiting on others, inside the workbench shell as it is. Success: in the fourth session, a participant can name their next item and open its fix within ten seconds of landing, without asking where to look.

## Who it's for

**Primary:** [[2026-11-04-supply-overview-1-roles#R1|R1]] Implementation team member: desktop, long interrupted sessions, expert in data and new to the tool's words  
**Not optimized for:** [[2026-11-04-supply-overview-1-roles#R2|R2]] Client contact, served on the next release page (V4); [[2026-11-04-supply-overview-1-roles#R3|R3]] Product team member, served on Usage › Products (V3)

## Principles for this feature

1. The page is a work list, not a dashboard: every element answers "what do I do next?" ([[2026-11-04-supply-overview-2-tasks#T1|T1]])
2. One order, the engine's. One marker per item, never two competing scales ([[2026-11-04-supply-overview-3-content#Inventory|C7]])
3. Every item names its fix and opens it in one click; no tile, count or chip that leads nowhere ([[2026-11-04-supply-overview-2-tasks#T2|T2]], [[_discussions/2026-10-22-authoring-and-onboarding-flow#D15|D15]])
4. Say it once: what's in Needs you isn't repeated by a banner, a strip or a card on the same page ([[2026-11-04-supply-overview-3-content#Removed / deferred|stage 3, C24 to C26]])
5. Empty means checked, and says when ([[2026-11-04-supply-overview-5-flows#F1|F1]])

## Default view

In order of emphasis. Every row traces to a content item, a group, a task and a role.

| ID | Element | Shows | Group | Serves | Role |
|---|---|---|---|---|---|
| B1 | Page title: the client's name | [[2026-11-04-supply-overview-3-content#Inventory\|C1]] | [[2026-11-04-supply-overview-4-ia#G1\|G1]] | [[2026-11-04-supply-overview-2-tasks#T1\|T1]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] |
| B2 | Needs you: the ranked list, top five above the fold at 1440 × 900 | [[2026-11-04-supply-overview-3-content#Inventory\|C2]] | [[2026-11-04-supply-overview-4-ia#G2\|G2]] | [[2026-11-04-supply-overview-2-tasks#T1\|T1]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] |
| B3 | Item row, left: marker, title, consequence | [[2026-11-04-supply-overview-3-content#Inventory\|C7]], [[2026-11-04-supply-overview-3-content#Inventory\|C3]], [[2026-11-04-supply-overview-3-content#Inventory\|C4]] | [[2026-11-04-supply-overview-4-ia#G2\|G2]] | [[2026-11-04-supply-overview-2-tasks#T1\|T1]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] |
| B4 | Item row, right: home, then the action button naming the fix | [[2026-11-04-supply-overview-3-content#Inventory\|C5]], [[2026-11-04-supply-overview-3-content#Inventory\|C6]] | [[2026-11-04-supply-overview-4-ia#G2\|G2]] | [[2026-11-04-supply-overview-2-tasks#T2\|T2]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] |
| B5 | List foot: "Every open item (n)" | [[2026-11-04-supply-overview-3-content#Inventory\|C8]] | [[2026-11-04-supply-overview-4-ia#G2\|G2]] | [[2026-11-04-supply-overview-2-tasks#T1\|T1]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] |
| B6 | Empty state in place of the list | [[2026-11-04-supply-overview-3-content#Inventory\|C9]] | [[2026-11-04-supply-overview-4-ia#G2\|G2]] | [[2026-11-04-supply-overview-2-tasks#T1\|T1]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] |
| B7 | One muted line: waiting on others, by whom | [[2026-11-04-supply-overview-3-content#Inventory\|C10]] | [[2026-11-04-supply-overview-4-ia#G3\|G3]] | [[2026-11-04-supply-overview-2-tasks#T7\|T7]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] |
| B8 | Navbar: next release, staged count and step (unchanged) | [[2026-11-04-supply-overview-3-content#Inventory\|C11]] | [[2026-11-04-supply-overview-4-ia#G5\|G5]] | [[2026-11-04-supply-overview-2-tasks#T3\|T3]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] |
| B16 | Supply map on landing | [[2026-11-04-supply-overview-3-content#Inventory\|C19]] | [[2026-11-04-supply-overview-4-ia#G2\|G2]] | [[2026-11-04-supply-overview-2-tasks#T8\|T8]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] |
| B9 | Shell: explorer, search, tabs (unchanged) | [[2026-11-04-supply-overview-3-content#Inventory\|C12]], [[2026-11-04-supply-overview-3-content#Inventory\|C13]], [[2026-11-04-supply-overview-3-content#Inventory\|C14]] | [[2026-11-04-supply-overview-4-ia#G4\|G4]] | [[2026-11-04-supply-overview-2-tasks#T6\|T6]], [[2026-11-04-supply-overview-2-tasks#T2\|T2]] | [[2026-11-04-supply-overview-1-roles#R1\|R1]] |

## Secondary views

These exist already in Workbench v4. The brief only moves content to them; it doesn't redesign them.

| ID | View | Reached from | Shows | Serves |
|---|---|---|---|---|
| B10 | [[2026-11-04-supply-overview-4-ia#V1\|V1]] Every open item | B5; B7 opens it filtered | [[2026-11-04-supply-overview-3-content#Inventory\|C16]], [[2026-11-04-supply-overview-3-content#Inventory\|C18]] | [[2026-11-04-supply-overview-2-tasks#T1\|T1]], [[2026-11-04-supply-overview-2-tasks#T7\|T7]] |
| B11 | [[2026-11-04-supply-overview-4-ia#V2\|V2]] Coverage | Explorer, search | [[2026-11-04-supply-overview-3-content#Inventory\|C19]] | [[2026-11-04-supply-overview-2-tasks#T4\|T4]] |
| B12 | [[2026-11-04-supply-overview-4-ia#V3\|V3]] Usage › Products | Explorer's foot | [[2026-11-04-supply-overview-3-content#Inventory\|C20]] | [[2026-11-04-supply-overview-2-tasks#T9\|T9]] |
| B13 | [[2026-11-04-supply-overview-4-ia#V4\|V4]] Next release | B8 | [[2026-11-04-supply-overview-3-content#Inventory\|C22]] | [[2026-11-04-supply-overview-2-tasks#T3\|T3]], [[2026-11-04-supply-overview-2-tasks#T8\|T8]] |
| B14 | [[2026-11-04-supply-overview-4-ia#V5\|V5]] Item's home | B4 | [[2026-11-04-supply-overview-3-content#Inventory\|C15]], [[2026-11-04-supply-overview-3-content#Inventory\|C17]] | [[2026-11-04-supply-overview-2-tasks#T2\|T2]] |
| B15 | [[2026-11-04-supply-overview-4-ia#V6\|V6]] Administration, Register a system | Explorer's foot, Systems "+", search | [[2026-11-04-supply-overview-3-content#Inventory\|C21]], [[2026-11-04-supply-overview-3-content#Inventory\|C23]] | [[2026-11-04-supply-overview-2-tasks#T5\|T5]] |

## Flows the design must support

- [[2026-11-04-supply-overview-5-flows#F1|F1]] Work the next item: one click from the list to the fix, in a new tab
- [[2026-11-04-supply-overview-5-flows#F2|F2]] Is the next release ready: a glance at the navbar, one click to the release

## States

| State | Where | What it says | What it offers |
|---|---|---|---|
| Nothing needs you | B6 | "Nothing needs you at Thistlewood. Every primitive an enabled product reads is supplied. Checked 09:40." | Nothing further; Coverage stays in the explorer |
| Issues couldn't load | B2 | "Couldn't check what needs you. Last checked 08:15." Previous list kept and marked stale | Retry |
| Locked action | B14 (item's home) | "Locked by central", owner, reason | The routes open instead |
| Resolved meanwhile | B14 | "Already resolved by J. Alvarez at 10:02" | Close the tab |
| Waiting for approval | B8 | "Next release · 7 changes · Waiting for D. Brandt" | Opens the release |

## Constraints

- The shell (explorer, tabs, search, navbar) is out of scope; change only the overview's body.
- A screen shows, collects and emits; it never decides. The list's order and each item's marker come from the engine; the basis is one click away on the item's home.
- Words from the label glossary ([[_ux/2026-10-22-authoring-and-onboarding-flow#Label glossary|label glossary]]): "primitive", "rows", "Status" not "Health".
- The healthcare domain and synthetic people of the fourth session: Thistlewood Health, J. Alvarez, D. Brandt.
- Low fidelity, one layout, on the Cashmere design system as the rest of the workbench.

## Do not show

The things a designer will be tempted to add back, each with the stage that cut it.

- The supply map on the landing page (stage 3, C19; it's on Coverage)
- The supply strip, systems → primitives → products (stage 3, C25)
- Product readiness bars (stage 3, C20; Usage › Products)
- A proposals card, or any card or tile per category (stage 3, C26; stage 4)
- The upgrade banner on this page (stage 3, C24; it stays on other pages)
- A Register a system button in the page header (stage 3, C21)
- Subtitle counts, rows-affected counts, opened-on dates on the list (stage 3, C27, C15, C16)
- Two markers per item (urgency and severity) (stage 3, C7)
- The watch list, prototype notes, the "Demo as" chip (stage 3, C28 to C30)

## Removed / deferred

Consolidated from stages 1 to 5, plus anything cut while writing the brief.

| Item | Stage | Decision | Reason | Revisit if |
|---|---|---|---|---|
| Central content as a role | 1 | Removed | Central's view is the hub page (D22) | Central works inside a client's workbench |
| The session audience as a role | 1 | Removed | Evaluators, not users | |
| Monitor every client | 2 | Removed | Central's task | |
| Compare a mapping at another system | 2 | Removed from this feature | Starts on a mapping page | |
| "Understand the workbench" | 2 | Removed | Serves the sessions | |
| C15 to C23 | 3 | Moved to secondary views | See stage 3 | See stage 3 |
| C24 to C30 | 3 | Removed | See stage 3 | See stage 3 |
| Data-model sections, map below the list, tiles | 4 | Removed | See stage 4 | See stage 4 |
| Register, spot-check and approve flows | 5 | Deferred to their own pages' flows | Not top tasks of the primary role | |
| A second layout alternative | 6 | Deferred | The IA isn't contested yet | The fourth session disputes cutting the map |

## Handoff

After approval, this brief becomes a new entry in the flow design's UX companion, [[_ux/2026-10-22-authoring-and-onboarding-flow]], as the next U number. **That is an edit to an existing note, so it's proposed here and not made** until Alex approves. The entry's fields come straight from this brief: Persona from Who it's for, Job from the assignment, The screen must show from Default view, Do not show from Do not show, and the planning prompt below.

```text
Overview pass on Data Supply Hub Workbench v4. Change only the
overview's body; keep the shell (explorer, tabs, Ctrl K, navbar with
the next release) exactly as it is.

Who: J. Alvarez, implementation team, working at Thistlewood Health.
They land here wanting to know what needs them, and leave on the page
where they fix it.

The page, top to bottom:
1. Title: "Thistlewood Health". No subtitle counts.
2. Needs you: one ranked list in the engine's order, top five visible
   at 1440 × 900 without scrolling. Each row: one marker (blocks a
   product now / can wait), the title, the consequence downstream; on
   the right, where it lives and one button naming the fix ("Add a
   concept map entry"). The button opens the item's home in a new tab.
   Foot: "Every open item (5)".
3. One muted line: "2 waiting on others: 1 on D. Brandt, 1 on central",
   opening the open-items list filtered.

Empty state: "Nothing needs you at Thistlewood. Every primitive an
enabled product reads is supplied. Checked 09:40." Load failure: keep
the previous list, marked stale, "Last checked 08:15", Retry.

Do not show on this page: the supply map (it stays on Coverage), the
supply strip, product readiness bars, a proposals card or any tiles,
the upgrade banner, a Register a system button, rows-affected counts,
opened-on dates, the watch list, prototype notes.

Low fidelity, Cashmere, one layout.
```

## Assumptions & open questions

Carried forward from earlier stages and still open.

- [ ] The implementation team decides what to work on from Needs you, not from the supply map (stage 3). The cut most likely to be disputed; test it first.
- [ ] One marker is enough to rank by (stage 3).
- [ ] Frequencies are guesses (stages 1 and 2).
- [ ] Whether the overview changes after go-live (stage 5).

## Gate

- [x] Every default-view element traces to a content item, a group, a task and the primary role
- [x] No element shows content that stage 3 removed or moved to a secondary view
- [x] Every primary-role top task has a flow listed here
- [x] Do not show and Removed / deferred are complete enough that a designer knows what not to add back
- [x] Trace check is clean

Trace check, 2026-11-04:

```text
[pasted at the gate]
```

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| 2026-11-04 | Draft | Initial version |
| 2026-11-04 | Proposed | At the gate |
| 2026-11-04 | Accepted | Simulated approval (worked example) |
