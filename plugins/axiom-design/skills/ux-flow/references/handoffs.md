# Handoffs to other skills

This process owns the staged path from a feature idea to an approved brief. Other skills do some neighboring jobs better. Hand off to them, or use them inside a stage, rather than redoing their work. Not every user has every skill. If one isn't available, carry on with this process and say what it would have added.

## Before stage 1

- **Raw research** (interview transcripts, support tickets, survey or NPS verbatims, usability notes): use `ux-superpowers:research-intake`, `design:research-synthesis`, or the EUXLab loop's `euxlab-create-personas-and-job-stories` (then `euxlab-synthesize`). Link their output from the hub's Inputs. Stage 1 then cites it as evidence and has fewer *assumed* answers.
- **A vague or contested ask:** use `euxlab-grill-the-ask`, or `euxlab-grilling` for a general interview, before creating the hub. This process's interviews are deliberately small (five questions per stage) and assume the feature is roughly agreed.
- **No research and no time:** proceed. The interview answers become *assumed*, and the Assumptions sections become the research plan. `design:user-research` can turn them into an interview guide.

## Inside stages

| Stage | Skill | Use it for |
|---|---|---|
| Any | `euxlab-evidence-standards` | Grading how well supported an assumption is |
| 1 | `ux-superpowers:persona-builder` | Fuller personas, if the team wants them. Stage 1 still needs exactly one primary role, and secondary roles that say where they're served. |
| 2 | `euxlab-outcome-vocabulary`, `ux-superpowers:jobs-to-be-done` | Writing top goals as job stories or outcome statements |
| 5 | `design:ux-copy` | Wording empty, error and lock states |
| 5 | `ux-superpowers:user-journey` | A whole-journey map across tools and channels. Stage 5's flows are narrower: one screen's top tasks. |
| Any | `euxlab-enterprise-ux-stance` | Checking a recommendation fits an enterprise context |

## After stage 6

- **Building the screens:** Claude Design, from the brief's planning prompt. Use `frontend-design` for coded prototypes.
- **Success metrics:** `ux-superpowers:telemetry-designer`. The task table's done-when lines are good starting outcomes.
- **Reviewing what was built:** `design:design-critique`, `design:accessibility-review`, `euxlab-design-review`. Ask the reviewer to check the screens against the brief's Default view and Do not show lists, as well as usability.
- **Engineering handoff:** `design:design-handoff`.
- **The design system:** the brief names it and its components; it doesn't define them. To document a component or pattern the brief needs and the system lacks, use `design:design-system`. That's a design-system decision, not a UX flow one.

## Overlaps to watch

- **`ux-superpowers:ux-discover`** runs a different discovery process and writes to `docs/ux-discovery/`. In a design vault (one with a `UX/` folder, or a schema v2 vault), use this process instead. Don't run both on the same feature.
- **`euxlab-design-brief`** writes a brief from research insights, with requirements tied to insights. This process's brief is tied to tasks and content. If the team ran the EUXLab loop, its requirements are inputs to stage 2.
- **The `axiom-design:design-docs` skill** handles design docs, ADRs and the `%% UX %%` companion workflow. This process feeds that workflow at the handoff. It doesn't replace it. In a schema v2 vault there is no companion: the UX notes are parts of the design, and that skill writes the design's other parts.
