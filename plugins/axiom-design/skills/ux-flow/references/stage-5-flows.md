# Stage 5: User flows

**Decides:** how the primary role does each of its top tasks, step by step: what they decide along the way, and what they see when the data is empty, stale, forbidden, or wrong.

**Template:** `ux-flow-5-flows-template.md`

## What a good stage 5 has

- **A flow per primary-role top task** (`## F1`). One flow may cover two top tasks when one leads straight into the other, such as "see what needs me" and "open where I fix it". In that case, list both on the `**Task:**` line.
- **Starts and Ends lines.**
  - Starts: the trigger, and where the person is.
  - Ends: the task's done-when from stage 2.
- **A click budget:** the task's constraint from stage 2, and what the flow actually uses. If the flow can't meet the budget, say why. That's a finding for the reviewer.
- **Numbered steps.** Each step names the group or view it happens in (G or V) and the content it uses (C), as links. A step that needs content the IA doesn't have is a gap. List it as an open question; don't add it here.
- **Decision points:** what the person decides, on what information, and where each answer goes. A Mermaid flowchart helps.
- **Error & empty states:** a table of state, what the person sees, and what they can do next. Cover at least:
  - **Nothing to do (empty).** It must not look like a failed load. Say that it checked, and when.
  - **Couldn't load, or stale.** Keep the last good data, marked stale, with a retry. Never show an empty list.
  - **Not allowed.** Whether the problem is role, permission or a lock, show the control disabled with the reason, and the route that's open instead.
  - **Changed meanwhile,** where several people work the same items.

  None of these may be a dead end: each offers a next step.
- **A state matrix,** when more than three conditions change what the screen shows (locked, waiting, partly supplied, stale, first use). One row per condition: if this, the person sees that, and can do this, and whether the state is new or changed. Writing it as a table stops anyone, QA most of all, from having to work out a state themselves. Mark each state New or Changed, so a tester knows what to test.
- **A reader who tests.** Before proposing, ask who will test the screens (QA, or the session facilitator) and put "has read the states" on the gate. Edge cases found here cost a line; found after build, they cost a rework.

## Question bank

- What does "nothing to do" have to say so it isn't mistaken for a failure?
- Can the action be one this person isn't allowed to take? What do they see then?
- What happens if two people work the same item?
- What's the slowest or least reliable data on this view, and what does stale look like?
- Does the flow differ for a first-time user? (If yes, is that a separate flow, or the same flow with a hint?)
- Where would wording help? (Hand off empty and error state wording to `design:ux-copy` if it's available.)
- Who tests this, and what states have caught them out on similar screens?

## What to cut here

- Flows for secondary roles: they belong to their own views' flows.
- Flows for rare tasks.
- Steps that a default, or the system, could take instead.
- Branches for situations nobody has seen.

List each one in Removed / deferred.

## Gate

The reviewer checks:

- every top task has a flow
- every flow meets its click budget, or says why not
- every flow has its empty and error states, with no dead ends
- every step uses only stage 3 content and stage 4 groups
- whoever tests the screens has read the states
