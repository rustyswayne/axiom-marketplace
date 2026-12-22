---
tags:
  - type/guide
project: "[[sdp-instrumentation]]"
---

# UX Flow Process Guide

**Project:** [[sdp-instrumentation]]  
**Details:** [[UX Flow Reference]]  
**Worked example:** [[2026-11-04-supply-overview]]  
**Status view:** [[UX Flow Status.base]]

---

How we get from "we have a feature idea" to a design brief the team has approved, doing the UX thinking before anyone draws a screen. This note is the path; [[UX Flow Reference]] has the details for when you need them.

## What it's for

Hand anyone, Claude included, a feature list and ask for a design, and the result is close but too complex. The list says nothing about priority, so everything looks equally important and everything goes on screen.

This process supplies the priority first: one primary user, their most important tasks, and a content item has to name the task it serves before it earns a place on the page. What gets cut, and why, is written down, so the simplification is something a reviewer agrees to, not something that happened quietly.

**What it bought on the supply overview** ([[2026-11-04-supply-overview|the worked example]]): 30 things were on or around the landing page. After the process, 14 stay visible, and 8 of those are parts of one list. The supply map, the supply strip, product readiness bars, the proposals card, the upgrade banner and a page-header button move to other pages or go, each with a reason someone can argue with. What's left is the client's name, one ranked list of what needs you with each fix one click away, and one line saying what's waiting on others.

`Designs/` is for architecture and visual design. `UX/` is for the work that comes before visual design.

## When to use it, and when not

**Use it for** a new screen or page, a redesign, a screen people say is cluttered or confusing, or any feature list where someone asks "what goes on the page?"

**Don't use it for:**

- copy fixes, bugs, or a small change to a screen that already has an approved brief; if the change puts something new on the default view, take it through that feature's stage 3 instead of starting over
- a screen whose content is fixed by regulation or by another system
- a throwaway prototype for one session; say what it's for in the session plan instead

If a stage has nothing to decide (one obvious user, say), the note can be short. Don't pad it.

## Your first feature

| Step | You say or do | What happens |
|---|---|---|
| 1 | Tell Claude: "Run the UX flow on [the feature], for [whoever it's for if you know]." Point it at anything that exists: a design doc, a prototype, tickets. | Claude creates `UX/YYYY-MM-DD-{slug}/` with a hub note, and asks up to five questions about who uses it. |
| 2 | Answer the questions. "I don't know" is a fine answer; it gets written down as a guess. | Claude drafts stage 1, checks it, fills in **Review this** at the top, and stops. |
| 3 | Open the note in Obsidian. Read **Review this**, then whatever it points you to. | |
| 4 | Say "approved", or what to change. | Claude records your approval and asks stage 2's questions. |
| 5 | Repeat for stages 2 to 6. | Each stage builds only on what you approved. |
| 6 | When the brief is approved, hand its Claude Design prompt to whoever builds the screens. | If the feature has a design doc, Claude proposes the brief as a UX companion entry and asks before writing it. |

Rough time, not measured: answering an interview takes 5 to 10 minutes; reviewing a stage takes 10 to 20, and stage 3 takes the longest. The whole thing is a few hours of your time, spread over as many days as reviews take.

You can also run it by hand, from the templates; see [[UX Flow Reference#Running it by hand|Running it by hand]].

## The six stages

```mermaid
flowchart LR
  I[Feature idea] --> S1[1 Roles] --> G1{Approved?} --> S2[2 Tasks] --> G2{Approved?} --> S3[3 Content] --> G3{Approved?} --> S4[4 IA] --> G4{Approved?} --> S5[5 Flows] --> G5{Approved?} --> S6[6 Brief] --> G6{Approved?} --> D[Visual design]
```

| # | Stage | Decides |
|---|---|---|
| 1 | Roles & personas | Who uses this, and the **one** primary role the default view is built for |
| 2 | Goals & tasks | What each role is trying to do, how often, and how much it matters; the primary role's top tasks |
| 3 | Content inventory | Everything anyone asked for, each linked to a task, and whether it's visible, moved elsewhere, merged or removed |
| 4 | Information architecture | How the kept content is grouped (by task, not by data model) and how people reach the rest |
| 5 | User flows | How the primary role does each top task, including what they see when it's empty or goes wrong |
| 6 | Design brief | What visual design builds, what it must not add back, and the prompt for Claude Design |

Stage 3 is where most of the cutting happens. Stages 1 and 2 make it possible: you can only cut an item against a task, and only weigh a task against a role.

## Three rules

**A person approves each stage before the next one starts.** Claude drafts, checks and proposes; it never approves. A stage built on unapproved guesses gets cut against the wrong priorities, and nobody notices until the brief.

**Everything traces back.** Every item links to what justifies it: a brief element to the content it shows, content to the task it serves, a task to its role. Anything that can't is flagged by the trace check, a script Claude runs at every gate.

**The cutting rule:**

> An item is visible by default only if it serves a primary-role task that is frequent or critical. An item that serves only secondary roles, or only rare tasks, moves to a secondary view. An item that serves no task is removed, unless someone names the task it serves; then that task goes into stage 2 first.

Every note ends with a Removed / deferred table: what was cut, why, and what would make you revisit it. When the rule can't decide between two items, a product principle from [[UX Principles]] breaks the tie; the team adopts those principles together, and Claude only drafts candidates.

## If you're reviewing a stage

1. Read **Review this** at the top. It names the main decision, the choices most likely to be disputed, the guesses that would change a decision if wrong, and the calls that are yours.
2. Read Removed / deferred. Would you defend each cut to whoever asked for the item? If not, name the task it serves.
3. Look at the Assumptions marked Low confidence. Would you accept them for now?
4. Work through the Gate checklist at the bottom, then say "approved" or what to change.

You don't need to read every table. If **Review this** and the cuts look right, the trace check has done the rest.

## If you've been handed a brief

The brief says what the screens must do and for whom, not how they look. Build the Default view table top to bottom, the States, and nothing on the **Do not show** list. If you need something that isn't in the brief, don't add it: ask for it to go through stage 3, so it's weighed against the tasks like everything else.

## When people push back

- **"Can we keep X?"** Name the task it serves. If it's a real task, stage 2 gets it and stage 3 re-weighs the item. If nobody can name one, the cut stands, and its "revisit if" says what evidence would bring it back.
- **"We don't have any research."** Go ahead anyway. The guesses are labeled as guesses, with what each would change if wrong, and that list becomes your research plan.
- **"There are two primary users."** Then there are two features, or two views. One default view can't be built for two people.
- **"This is a lot of process for one screen."** Then the screen probably doesn't need it; see When not to use it. For screens that do, most of the effort is the reviews, and those are the point.
- **"The designer will just add it back."** That's what the Do not show list is for, and why each item on it says which stage cut it.

## More

[[UX Flow Reference]] covers statuses and approval, IDs and links, the decision values, assumptions, principles, the trace check, folder names, running it by hand, and which other skills to use when.
