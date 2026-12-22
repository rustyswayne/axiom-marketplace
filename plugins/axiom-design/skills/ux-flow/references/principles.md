# Product principles

A UX flow cuts by the cutting rule. Most of the time the rule decides: an item serves a frequent primary-role task, or it doesn't. Sometimes it ties. Two items serve tasks of the same weight, and there's room for one. Then a product principle decides, and the cut's reason cites it.

Principles are product-wide, not per feature. They live in one note, `UX/UX Principles.md`, made from `ux-principles-template.md`. In a schema v2 vault each principle is its own note in `40-principles/`, cited by name and adopted through its `status`: see `vault-v2.md`, which replaces the note name, the `P#` numbers, and the `**Principle status:**` line described here.

## What a principle is

NN/g's definition: "value statements that describe the most important goals that a product or service should deliver for users and are used to frame design decisions." Each one:

- **takes a stand.** It names the value it beats, on an `**Over:**` line, and that value is one people would reasonably argue for. "Clarity over everything" isn't a principle. "Act over observe" is, because some people want the overview.
- **says why it matters to the user,** not to the team.
- **is short and memorable.** Three to seven in all. NN/g found that with ten or more, most get forgotten.
- **doesn't conflict with another principle,** or says on a `**Holds when / yields when:**` line which one wins where.

A principle is not:

- **a usability heuristic.** Everyone already has "make errors visible".
- **a component rule.** "Dropdowns for long filter lists" belongs to the design system.
- **the primary role.** "The implementation team comes first" is stage 1's decision for one feature. A principle holds across features.

## Who writes them, and the skill's part

The team writes and adopts principles, together. Principles that one person wrote don't get followed. So the skill:

- **never marks a principle Adopted.** A person changes `**Principle status:**` after the team agrees, and records the session under How these were adopted.
- **may draft candidates** when asked, or when a brief's Beyond this feature section proposes one. A candidate is an edit to the principles note, so show it and ask first, except when the note is being created for the first time at the user's request.
- **doesn't invent a principle mid-stage to justify a cut.** If a cut needs a principle that doesn't exist, give a plain reason, and add the would-be principle to the brief's Beyond this feature table as a proposal.

Citing a candidate is allowed, and the trace check warns about it. The warning tells the reviewer that the cut rests on something the team hasn't agreed yet.

## Drafting candidates

NN/g's four steps, in the form this process uses them:

1. **Core values.** Read the product's vision, the design docs, and the decisions people have made in review. Decisions where someone overruled a reasonable alternative are the richest source: they show a value winning.
2. **Why each matters to users.** Write the user's gain, and what they lose without it.
3. **Common tradeoffs.** Name the value each one beats. If it beats nothing anyone wants, it's a platitude; drop it.
4. **Write, compare, iterate.** Several people draft each one, then compare and vote or merge. The skill's drafts are one input to that, not the result.

Fill in **Came from** with a link to the decision or brief each candidate was drawn from, so the team can check that it's real.

## Using them in a stage

- **Stage 3 and 4 interviews:** when a cut is close, ask "which principle decides this?" If the answer is none, it's a judgment call for the reviewer, and the note says so.
- **Removed / deferred reasons:** cite `[[UX Principles#P1\|P1]]` where a principle decided the cut.
- **The brief:**
  - Under Principles, list the product principles it relies on and where each decided something. The brief's own feature principles go beneath them.
  - Under Beyond this feature, list decisions that would apply to other screens. Propose each one as a candidate, or keep it local with a reason.

## Local or global

A decision is **global** if another screen in the product would face the same tension and should resolve it the same way: "every count opens the set it counts". It's **local** if it depends on this screen's content or layout: "top five above the fold at 1440 × 900". Only global decisions become candidate principles. The rest stay in the brief.

## No principles note yet

Carry on without one: cut reasons stand on the cutting rule and the tasks. At the brief, if Beyond this feature has two or more global decisions, suggest starting the note from them, and say the team has to adopt them.
