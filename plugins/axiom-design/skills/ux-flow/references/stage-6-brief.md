# Stage 6: Design brief

**Decides:** what visual design builds, for whom, and what it must not add back. The brief introduces nothing new: every element traces to a content item, a group, a task and a role from stages 1 to 5.

**Template:** `ux-flow-6-brief-template.md`

## What a good brief has

### The assignment

One paragraph:

- the screen
- the primary role
- what they arrive wanting and leave having done
- a success test someone could run in a session ("names their next item and opens its fix within ten seconds, without asking where to look")

### Who it's for

- the primary role, with its context of use in one line
- the secondary roles, each with the view where it's served

### Principles

Two parts:

- **Product principles this brief relies on:** each `[[UX Principles#P1|P1]]` the earlier stages cited, and where it decided something ("P1: the supply map's move to Coverage"). Say which are still candidates.
- **For this feature:** at most five, each specific to this screen and linked to the finding it comes from. If one would apply to other screens too, it goes only under Beyond this feature. They are the arguments a designer will need when someone asks for something to be added back. For example: "Top five above the fold at 1440 × 900."

See `principles.md`.

### Default view

A table of elements in order of emphasis. Each row:

| ID | Element | Shows | Group | Serves | Role |
|---|---|---|---|---|---|
| B1 | Element as the designer would name it | C links | G link | T links | R1 link |

- Only Visible content.
- Only primary-role tasks.
- Only the primary role.

The trace check enforces all three.

### Secondary views

A table of the views that hold the moved content:

| ID | View | Reached from | Shows | Serves |
|---|---|---|---|---|

If they exist already, say the brief only moves content to them.

### Flows, states and constraints

- **Flows the design must support:** link each F from stage 5, with its click budget.
- **States:** every empty, error, lock and stale state from stage 5, with its words.
- **Constraints:**
  - what's out of scope (often the shell)
  - invariants the screens inherit (in this vault: "a screen shows, collects and emits; it never decides")
  - vocabulary, from the label glossary if there is one
  - the domain and the synthetic people for the prototype
  - the design system
  - fidelity, and the number of alternatives

### Do not show

The items a designer will be tempted to add back, each with the stage and the ID that cut it. This list is what keeps the simplification intact through visual design.

### Removed / deferred

Don't copy the stages' tables. Write one line per stage with its counts, linking to the stage's own table for the reasons, and list in full only what was cut while writing the brief. The designer's list is Do not show; the record is in the stage notes. Repeating them makes the brief long without telling anyone anything new.

### Trace check

Don't paste the trace output here; the hub holds it. Tick the gate item and link to the hub's Trace check section.

### Handoff

The Claude Design planning prompt, written from the brief:

- the assignment
- what to keep unchanged
- the default view's elements, top to bottom, with real example content
- the empty and error states
- the Do not show list
- fidelity, and the design system by name

Put the design system on its own `**Design system:**` line above the prompt. Where one exists, the prompt names its components ("the standard page header, the list row with a trailing button") rather than describing them from scratch, so the designer and the developer mean the same thing by each name. If there's no design system, say so.

In a legacy vault with `_ux/` companions, the brief becomes the next U entry in the related design's companion (a schema v2 vault has no companion; the brief is a part of the design):

| U entry field | Comes from |
|---|---|
| Persona | Who it's for |
| Job | The assignment |
| Scenario | The prompt's example content |
| The screen must show | Default view |
| Do not show | Do not show |
| Planning prompt | The prompt |

Writing that entry edits an existing note, so propose it and ask before writing.

### Assumptions & open questions

The ones still open from earlier stages, so the designer knows which choices rest on guesses. Each keeps its confidence and its stage. Put the cut most likely to be disputed first, then the rest from Low to High confidence, and say how a session could test the Low ones.

### Beyond this feature

Decisions made in this flow that another screen would face too. For each, decide: **global**, so propose it as a candidate principle, or **local**, with the reason. See `principles.md`, "Local or global". Adding a candidate edits `UX/UX Principles.md` (in a schema v2 vault, it is a new `proposed` note in `40-principles/`), so show the user the entry and ask before writing it.

## Question bank

- Should this go to an existing Claude Design project (same shell, same data) or a new one?
- Fidelity, and how many alternatives? (Two only where the IA is contested.)
- Is the shell or navigation in scope?
- Which words must the screen use, and which must it avoid?
- Who will review the built screens, and against what?
- Which design system, and which of its components, should the prompt name?
- Did any decision here apply beyond this screen?

## Gate

The reviewer checks:

- every default-view element traces C → G → T → R1
- nothing removed or secondary appears in the default view
- every top task has a flow listed
- Do not show is complete enough that a designer won't add things back
- Beyond this feature lists every global decision
- the trace check is clean
