---
name: ux-flow-trace-check
description: Audit a UX flow folder (a hub note plus its stage notes for roles, tasks, content, IA, flows, and brief) for broken traceability and cutting-rule violations, using a bundled deterministic script. It catches content with no task, tasks with no role, anything other than exactly one primary role, visible content that serves only secondary roles, cuts with no stated reason, visible content not placed in exactly one group, top tasks with no flow, brief elements that show removed or secondary content, and stages started before their gate, and it reports how much was kept, moved, and removed. Use this whenever someone is about to approve, review, or sign off a UX flow stage or design brief; asks to check traceability, find orphans, or see "what isn't linked to a task"; asks whether a brief really traces back to user tasks; wants simplification counts (how much was cut); or has edited stage notes by hand. Run it at every gate of the ux-flow process, even if nobody asks.
---

# UX flow trace check

A read-only audit of one UX flow feature folder. The `axiom-design:ux-flow` process relies on two promises:

- every item traces back (brief element → content → task → role)
- nothing is cut without a reason

This skill checks both mechanically, so a reviewer doesn't have to chase wikilinks by eye.

## Run it

Paths that start with `../../` are relative to this skill's folder. Call scripts by their absolute path from the current working folder, and do not `cd` into the skill.

```bash
uv run "../../scripts/trace_check.py" "<feature folder or its hub note>"
uv run "../../scripts/trace_check.py" "<folder>" --json     # machine-readable
```

- **Exit code 0** means no errors. Warnings are allowed.
- **Exit code 1** means errors were found.
- **Exit code 2** means a bad path.

The script only reads. Fix findings in the notes themselves, where the change can be reviewed.

Also run the formatting check on any note you change:

```bash
uv run "../../scripts/check_md_format.py" "<folder>"/*.md
```

Both scripts are in the plugin's shared `scripts/` folder, the same copies `axiom-design:design-docs` and `axiom-design:ux-flow` use.

**Finding the folder:** in a legacy vault, features live at `UX/YYYY-MM-DD-{slug}/`. If the user names a feature loosely ("the supply overview"), list `UX/` and match on the slug. In a schema v2 vault (`find_vault.py` prints `layout: v2`), a UX flow lives in its design's folder, `50-designs/{slug}/`: pass that folder. The script sees the layout from the folder itself, checks only the UX hub (`{slug}.ux`) and the stage notes (`{slug}.ux-N-{name}`), and leaves the design hub, other parts, and the log alone. There, also lint the vault with the plugin's copy of the script (a vault's own `_meta/scripts/vault.py` may be older): `uv run "../../scripts/vault.py" "<vault>" lint`.

## Read the result

The summary line gives the simplification counts, for example "Content 30: 14 visible by default, 9 secondary, 7 removed". Report them. They're the headline of whether the process simplified anything.

The summary also reports, when the notes have them:

- **Change counts** ("Change: 1 new, 3 changed, 26 existing"). Mostly Existing means the redesign moves things rather than changing them. Say so.
- **Open assumptions by confidence.** Point the reviewer to the Low ones first.
- **Principles cited,** and which are only candidates. A cut that rests on a candidate rests on something the team hasn't agreed.

Then go through the errors, one by one:

- For each error, say what it means and what the fix is. `references/findings.md` explains each one.
- Group the errors by stage.
- Say which stage would have to reopen if the fix changes an Accepted stage.

## What to do with the result

- **Inside a ux-flow run:** fix the errors before proposing the stage. Paste the summary into the hub's Trace check section, with the date.
- **For a reviewer:** give them the findings, and suggest the fixes. Don't edit notes unless they ask. A trace-check finding often signals a decision, not a typo. For example, "C32 serves only a secondary role" asks the reviewer whether to move it to a secondary view or to add a primary-role task.
- **For the brief:** a clean check is one of the brief's gate items. If it isn't clean, the brief isn't ready.

## What it doesn't check

It doesn't judge whether:

- the primary role is the right one
- a task's frequency is true
- a cut was wise
- a principle is a good one, or a confidence is honest

Those are the reviewer's calls, prompted by each note's Gate checklist. The check reads the notes' structure as described in `references/findings.md`: ID-only headings, Inventory table rows, aliased wikilinks. Hand-written notes that don't follow that structure produce false findings; adjust the note, not the script.
