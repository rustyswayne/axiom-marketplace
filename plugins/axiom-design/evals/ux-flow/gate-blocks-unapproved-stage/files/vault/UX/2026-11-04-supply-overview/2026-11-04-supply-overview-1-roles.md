---
tags:
  - status/accepted
  - type/ux-flow-stage
  - example
project: "[[sdp-instrumentation]]"
umbrella: "[[2026-11-04-supply-overview]]"
stage: 1
stage_name: Roles & personas
status: Accepted
primary_role: "Implementation team member"
approved_by: "Simulated (worked example)"
approved_on: "2026-11-04"
---

# Stage 1, roles and personas: The client's supply overview

**Status:** Accepted  
**Date:** 2026-11-04  
**Authors:** Claude (worked example)  
**Hub:** [[2026-11-04-supply-overview]]  
**Primary role:** Implementation team member

---

Who uses this feature, in what context, and the one role its default view is built for. Every later stage links back to a role here. A role that isn't primary still matters; it just doesn't get to shape the default view.

## Interview

Asked before drafting: at most five questions, each aimed at a priority the team knows but hasn't written down. An answer marked *assumed* is a guess until someone confirms it, and it also goes under Assumptions & open questions.

| # | Question | Answer | Source |
|---|---|---|---|
| Q1 | Of everyone who can open a client's workbench, whose day is worst if the landing page is wrong? | The implementation team: it registers, maps, configures and releases at the client, so the landing page is where its day starts. | [[2026-10-22-authoring-and-onboarding-flow]] §1 |
| Q2 | Does central content work from this page? | No. Central's view of record is the hub page, built for many clients; the workbench is the client's. | [[_discussions/2026-10-22-authoring-and-onboarding-flow#D22\|D22]] |
| Q3 | What does the implementation team arrive wanting to know? | "What needs me at this client, and where do I fix it?" The workbench spec puts it as "the work comes to you in Needs you". | `wb4-spec.md`; *assumed* wording |
| Q4 | How much do they already know? | A lot about data and source systems, little about this tool's vocabulary. Three sessions' confusion was about context (where am I, what does this apply to), not engine behavior. | [[_discussions/2026-10-11-ux-led-prototype#D116\|D116]], [[_discussions/2026-10-11-ux-led-prototype#D120\|D120]] |
| Q5 | Do the client contact and product teams land here too? | Rarely. The client contact comes to approve the next release once; a product team checks whether its product is supplied. Both would follow a link to a page of their own. | *assumed* |

## Primary role

### R1

**Role:** Implementation team member (in the prototype, J. Alvarez)  
**Priority:** Primary  
**Who they are:** Works at one client at a time, on the client's behalf: registers system instances, maps source objects to primitives, configures, stages changes in the next release, and after go-live works holds, drift and suggestions. Increasingly "forward engineering for the core corpus" (flow §1).  
**Context of use:** Desktop, wide screen, long working sessions broken by calls and messages; returns to the landing page between pieces of work to pick the next one. Time pressure comes from onboarding dates and from the client waiting on a release. Expert in data and source systems, new to this tool's words (primitive, mapping, release).  
**What they arrive wanting to know:** "What needs me at Thistlewood right now?" and then "Where do I fix it?"  
**Why this role is primary:** They use the workbench most often, and everything that reaches the client's next release passes through them. If they can't see their next piece of work, nothing else on the page helps.  
**Evidence:** [[2026-10-22-authoring-and-onboarding-flow]] §1 and §7; `wb4-spec.md`; frequency is *assumed*.

## Secondary roles

Do not optimize the default view for these roles. Each one is served somewhere else: a secondary view, a link, a report, another product.

### R2

**Role:** Client contact (in the prototype, D. Brandt)  
**Priority:** Secondary  
**Context of use:** Occasional; arrives from a message saying a release is waiting. Knows the client's systems and obligations, not the tool.  
**What they need from this feature:** To know a release is waiting for them, and to approve it once, as a whole.  
**Where they're served instead:** The next release's own page, reached from the navbar and from the message that asks for approval.  
**Why not primary:** They come a few times a month at most, and for one act that has its own page.  
**Evidence:** [[_discussions/2026-10-22-authoring-and-onboarding-flow#D9|D9]], [[_discussions/2026-10-22-authoring-and-onboarding-flow#D17|D17]]

### R3

**Role:** Product team member (in the prototype, L. Chen, diabetes outreach)  
**Priority:** Secondary  
**Context of use:** Checks in while a product is enabled or incubating at a client; thinks in terms of its product, not systems.  
**What they need from this feature:** Whether their product is getting the primitives it reads here, and what's missing.  
**Where they're served instead:** Usage › Products, the product's readiness page.  
**Why not primary:** Their question is per product, and the workbench spec already moved products to Usage at Alex's request.  
**Evidence:** `wb4-spec.md`, "Not carried over"

## Removed / deferred

Roles someone proposed that this feature won't serve, or that were merged into another.

| Item | Decision | Reason | Revisit if |
|---|---|---|---|
| Central content (S. Patel) | Removed | Central works across clients from the hub page's fleet view; the workbench is the client's view ([[_discussions/2026-10-22-authoring-and-onboarding-flow#D22\|D22]], [[_discussions/2026-10-22-authoring-and-onboarding-flow#D20\|D20]]). | Central starts working inside one client's workbench |
| The session audience (two architects, the technical manager) | Removed | They evaluate the page; they don't use it. Their concern about complexity is a success criterion, not a role. | Never as a role; their reactions go in the UX companion's Sessions table |

## Assumptions & open questions

- [ ] **Assumption:** the implementation team opens the workbench daily during onboarding and weekly after go-live. *How we'd find out:* ask the three participants in the fourth session how often they'd open it, then watch the first real onboarding.
- [ ] **Assumption:** the client contact never needs the landing page. *How we'd find out:* show D. Brandt's path (message → release page) in the fourth session and ask whether anything is missing.
- [ ] **Question:** after go-live, is a central operations role (flow §1, "the gap after go-live") a user of this page? Not decided in the flow design.

## Gate

The reviewer checks these before setting the status to Accepted.

- [x] Exactly one primary role, and the reviewer agrees with it
- [x] Every secondary role says where it's served instead
- [x] The primary role's context of use is concrete: time pressure, expertise, environment
- [x] Every assumed interview answer is labeled and listed above

---

## Status History

| Date | Status | Notes |
|------|--------|-------|
| 2026-11-04 | Draft | Initial version |
| 2026-11-04 | Proposed | At the gate |
| 2026-11-04 | Accepted | Simulated approval (worked example) |
