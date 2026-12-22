---
type: part
status: accepted
summary: "Stage 2 of the supply overview UX flow: goals & tasks."
parent: "[[supply-overview]]"
created: 2026-11-04
tags: [area/supply]
depends_on:
  - "[[supply-overview.ux-1-roles]]"
implements: []
stage: 2
stage_name: Goals & tasks
primary_role: "Implementation team member"
approved_by: "Simulated (worked example)"
approved_on: "2026-11-04"
---

# Stage 2, goals and tasks: The client's supply overview

**Authors:** Claude (worked example)  
**Hub:** [[supply-overview.ux]]  
**Roles:** [[supply-overview.ux-1-roles]]

---

What each role is trying to get done. The top goal is the reason they come; tasks are what they do to reach it. Content in stage 3 has to link to a task here, so a task missing from this note means its content gets cut.

## Interview

| # | Question | Answer | Source |
|---|---|---|---|
| Q1 | When the implementation team opens the page, what's the first thing they do? | Pick the next piece of work and go to where it's done. | `wb4-spec.md` ("each item opens where you fix it"); *assumed* as first act |
| Q2 | How often do they register a new system? | A handful of times per client, during onboarding; rarely after. | *assumed*, from flow §7 |
| Q3 | Do they need the supply map to decide what to work on? | No: every cell that needs attention already appears as a Needs you item. They use the map to answer someone else's "is X supplied at Y?" | *assumed*, from how `pOverview()` builds both from the same issues |
| Q4 | Is "what's in the next release" a daily question? | Weekly, but it's high stakes: the client contact approves the whole release at once, and staged rows are held until then. | D9, D17 |
| Q5 | How fast does the next item need to be reachable? | On the landing page with no scrolling, and one click to where it's fixed. | *assumed*; the flow design's "no dead ends" (D15) |

## R1: Implementation team member (primary)

**Role:** [[supply-overview.ux-1-roles#R1|R1]]  
**Top goal:** Know what at this client needs me now, and get to where I fix it.  
**Top tasks:** T1, T2, T3

| Task | What they're doing | Frequency | Criticality | Notes |
|---|---|---|---|---|
| [[#T1\|T1]] | See what needs me, most urgent first | Many times a day | High | On landing, no scrolling for the top five items |
| [[#T2\|T2]] | Open the place where an item is fixed | Many times a day | High | One click from the item |
| [[#T3\|T3]] | Check whether the next release is ready, and what's holding it | Weekly | High | Glanceable from every page; one click to the release |
| [[#T4\|T4]] | Answer "is primitive X supplied at system Y?" | Weekly | Medium | ≤2 clicks; usually asked by someone else |
| [[#T5\|T5]] | Register a system that has just turned up | Monthly | Medium | During onboarding; findable, not prominent |
| [[#T6\|T6]] | Go to a specific system, primitive or mapping by name | Daily | Medium | Search or explorer, from anywhere |
| [[#T7\|T7]] | Know what's waiting on someone else | Weekly | Medium | To chase it; a count is enough until they ask for the list |

### T1

**Task:** See what needs me at this client, most urgent first  
**Role:** [[supply-overview.ux-1-roles#R1|R1]]  
**Done when:** They can name the next item to work on and why it's first.

### T2

**Task:** Open the place where an item is fixed  
**Role:** [[supply-overview.ux-1-roles#R1|R1]]  
**Done when:** They're on the system, mapping or primitive page with the fixing action in front of them.

### T3

**Task:** Check whether the next release is ready, and what's holding it  
**Role:** [[supply-overview.ux-1-roles#R1|R1]]  
**Done when:** They know how many changes are staged, which step the release is at, and what must happen before it can go to the client contact.

### T4

**Task:** Answer "is primitive X supplied at system Y?"  
**Role:** [[supply-overview.ux-1-roles#R1|R1]]  
**Done when:** They can say supplied, not supplied with its reason, or not read by any enabled product.

### T5

**Task:** Register a system that has just turned up  
**Role:** [[supply-overview.ux-1-roles#R1|R1]]  
**Done when:** The register-system wizard is open.

### T6

**Task:** Go to a specific system, primitive or mapping by name  
**Role:** [[supply-overview.ux-1-roles#R1|R1]]  
**Done when:** Its page is open.

### T7

**Task:** Know what's waiting on someone else  
**Role:** [[supply-overview.ux-1-roles#R1|R1]]  
**Done when:** They know how many items wait on the client contact or central, and can list them.

## R2: Client contact (secondary)

Secondary roles' tasks are listed so the cutting rule can see them. The content that serves them goes to secondary views.

**Role:** [[supply-overview.ux-1-roles#R2|R2]]  
**Top goal:** Approve the next release knowing what it changes.

| Task | What they're doing | Frequency | Criticality | Notes |
|---|---|---|---|---|
| [[#T8\|T8]] | Approve the next release, once, as a whole | Monthly | High | Reached from the request message |

### T8

**Task:** Approve the next release  
**Role:** [[supply-overview.ux-1-roles#R2|R2]]  
**Done when:** The release is approved or sent back with a reason.

## R3: Product team member (secondary)

**Role:** [[supply-overview.ux-1-roles#R3|R3]]  
**Top goal:** Know whether my product gets the data it reads at this client.

| Task | What they're doing | Frequency | Criticality | Notes |
|---|---|---|---|---|
| [[#T9\|T9]] | Check a product's readiness here | Weekly | Medium | Usage › Products |

### T9

**Task:** Check whether my product is supplied here, and what's missing  
**Role:** [[supply-overview.ux-1-roles#R3|R3]]  
**Done when:** They know which required primitives are missing and why.

## Removed / deferred

Tasks that aren't a person's (the system does them), belong to a role this feature doesn't serve, or are wishes rather than tasks.

| Item | Decision | Reason | Revisit if |
|---|---|---|---|
| Monitor every client's state | Removed | Central's task, served by the hub page's fleet view; central was removed in stage 1. | Central works in the workbench |
| Compare a mapping with the same primitive at another system | Removed from this feature | A real task, but it starts on a mapping page (the crumbs bar's system picker), not on the overview. | The overview gains a "by primitive" lens |
| "Understand what the workbench is" | Removed | Not a user's task: the prototype note explaining the workbench serves the session audience. Belongs in the session handout. | Never on the product |

## Assumptions & open questions

- [ ] **Assumption:** frequencies for T1 to T7 are guesses from the flow design, not observed. *How we'd find out:* ask the participants to rank T1 to T7 in the fourth session.
- [ ] **Assumption:** T4 is mostly asked by someone else (a product team, the client), which is why it's Medium. *How we'd find out:* same session; ask who asks it.
- [ ] **Question:** is "urgent" one scale or two? The hub ranks by urgency, then severity, and the spec says "To revisit: urgency and its why". T1 needs one order the person can trust.

## Gate

- [x] Every task has a frequency and a criticality
- [x] Every task links to one role
- [x] The primary role's top tasks are named, and the reviewer agrees they are the top ones
- [x] No task names a screen, widget or feature; each says what the person gets done

