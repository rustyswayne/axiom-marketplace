---
name: ux-flow
description: Run the staged, approval-gated UX process that does the UX thinking before visual design and makes simplification explicit: roles & personas, goals & tasks, content inventory, information architecture, user flows, then a design brief. One Obsidian note per stage, a short interview before each, every item traced to a task and a role, and a Removed / deferred list on every stage. Use it whenever someone wants to design, redesign, simplify or declutter a screen, page, dashboard or feature; says a design is too complex or has too much on screen; has a feature list and asks what belongs on the default view; asks for a primary user, task list, content inventory, IA, user flows or a design brief; or mentions the UX flow, a UX hub, stage notes, the UX/ folder, or approving a stage. Also use it before mockups or a Claude Design prompt for a feature with no approved brief. Prefer it over ux-superpowers:ux-discover in an Obsidian design-docs vault. Not for visual polish or critiquing finished screens.
---

# UX flow

A staged process that does the UX work before visual design. Six stages, one note each, and a person approves each note before the next one starts.

| # | Stage | Output | Reference |
|---|---|---|---|
| 1 | Roles & personas | Exactly one primary role; secondary roles marked "do not optimize the default view for these" | `references/stage-1-roles.md` |
| 2 | Goals & tasks | A top goal per role; a task table with frequency, criticality, constraints | `references/stage-2-tasks.md` |
| 3 | Content inventory | Every content item, linked to a task and a role, marked Visible / Secondary / Removed | `references/stage-3-content.md` |
| 4 | Information architecture | Default-view groups named for tasks; navigation; secondary views | `references/stage-4-ia.md` |
| 5 | User flows | Flows for the primary role's top tasks, with decision points and error and empty states | `references/stage-5-flows.md` |
| 6 | Design brief | The handoff to visual design; every element traced to stages 1 to 5 | `references/stage-6-brief.md` |

## Why it works this way

Designs from a bare feature list come out close but too complex. The list has no priority signal, so everything looks equally important and everything goes on screen. This process supplies the priority signal before anyone draws: one primary role, ranked tasks, and a content item has to name the task it serves before it earns a place on the default view. Simplification then shows up as a list a reviewer reads and agrees to, not something that happened quietly.

So the value isn't in the notes themselves. It comes from three things, and you should protect them even when the user is in a hurry:

- **The gates.** Each stage builds on decisions a person made, not on your guesses.
- **The traceability.** Anything without a link back to a task is visibly orphaned.
- **The cutting rule.** What was removed, and why, is on the page.

## Step 0: find where you are

**Check for a schema v2 vault first.**

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/find_vault.py"                      # the vault for this repo
uv run "<skill-dir>/../../scripts/find_vault.py" --start "<folder>"   # when the user names the vault folder
```

- **`layout: v2`:** read `references/vault-v2.md` now. In a v2 vault the notes live in the design's folder, have no dates in their names, keep status in one property, and cite principles by name. That file replaces the matching rules below and in `references/conventions.md`; everything else in this skill applies as written.
- **`layout: v1`:** use that folder as the vault and carry on below.
- **Exit 2:** `.teamwork/project.json` has a `vault` entry that cannot be used. Show the message; the fix is to keep only `name` (and `setting`) there.
- **Exit 3:** no vault is linked. Carry on below, which also covers a vault found from the working folder and work with no vault at all.
- **Exit 4:** the saved path points at another project's vault, or at a legacy vault when the repo names a schema v2 one. Say so, and offer `axiom-design:vault-init`.

**Find the vault (legacy layout).** Look, in this order, for:

1. a folder with `.obsidian/` or `UX/UX Flow Reference.md`, starting from the working directory and walking up. A folder with only a bare `UX/` subfolder may be design assets in a code repo: ask the user to confirm before using it as the vault
2. `$DESIGN_DOCS_VAULT`
3. a path the user gives

**Templates come from this plugin**, never from the vault: always use the copies in `<skill-dir>/assets/templates/` (the hub, the six stage templates, and the principles template). A vault no longer needs `Templates/ux-flow-*.md`, and copies left in one are ignored. In a v2 vault, never copy a template: `ux_flow_note.py` renders it with the v2 names and properties (see `references/vault-v2.md`). If there's no vault, write to `./ux-flow/YYYY-MM-DD-{slug}/` unless the user names a place.

**`{project}` in the templates** is the project note this work belongs to, written as a wikilink. Use the project note the vault already links features to (for example `[[sdp-instrumentation]]`); in a repo, use the repo's name (the default repository `name` in `.teamwork/project.json`, otherwise the git folder name). Ask when it isn't clear, and leave the `project` line out rather than guess.

**Find the feature.** Each feature is a folder `UX/YYYY-MM-DD-{slug}/` holding a hub `YYYY-MM-DD-{slug}.md` and stage notes `YYYY-MM-DD-{slug}-N-{roles|tasks|content|ia|flows|brief}.md`. If the user names a feature that has no folder, this is a new feature: go to "Starting a feature".

**Read the state.** Read the hub and the frontmatter of every stage note: `stage`, `status`, `approved_by`. The current stage is the lowest-numbered one that isn't Accepted. Tell the user in one line where things stand. For example: "Supply overview: stages 1–2 Accepted, stage 3 Proposed and waiting for your review."

**Read the principles.** If `UX/UX Principles.md` (tag `type/ux-principles`) exists, read it. Its principles break ties when the cutting rule doesn't decide. Note which are Adopted and which are only candidates.

Read `references/conventions.md` the first time you write a note in a session. It has the IDs, link syntax, status fields, and formatting rules the trace check depends on.

## Starting a feature

1. Agree a slug with the user (two to four words, lowercase, hyphenated) and use today's date.
2. Create the folder, and the hub from `ux-flow-hub-template.md`. Fill in the feature idea in the team's words, and list the inputs: existing designs, research, prototypes, tickets. Read those inputs now, because they're what makes your interview questions sharp.
3. If the team has raw research (transcripts, tickets, survey results) that hasn't been synthesized, suggest running a research-synthesis skill first and linking its output as an input. See `references/handoffs.md`.
4. Start stage 1.

## Running a stage

Read the stage's reference file before you start it. Then:

### 1. Gate check

Only start stage N if stage N−1 has `status: Accepted`. If it's Proposed, ask for the review instead of starting. If it's Draft, finish it.

This matters because each stage is built on the previous one's decisions. A content inventory drafted against unapproved tasks will be cut against the wrong priorities, and nobody will notice until the brief.

### 2. Interview first

Before drafting, ask **at most five** questions in one message, then wait. Good questions:

- Are aimed at a priority the team knows but hasn't written down: whose day is worst if this is wrong, what someone would fight to keep, what exists only for a demo, what happens most often.
- Aren't answerable from the inputs. Read the inputs first, and don't ask what's already written.
- Each come with your best guess, so the user can just say "yes" ("I'd guess the implementation team, because they act on every item. Right?").
- Are fewer than five when fewer will do.

The reference for each stage has a question bank. Record every question and answer in the note's Interview table with its source and a confidence (High, Medium or Low; see `references/conventions.md`).

If the user says to assume, skip, or decide yourself, answer your own questions from the inputs. Mark each such answer *assumed*, with Low confidence.

Copy an answer into Assumptions & open questions only if being wrong would change a decision in this note, and say what on its `*If wrong:*` line ("C19 returns to the default view; reopens stage 3"). A guess that changes nothing stays in the Interview table. This keeps the list short enough that a reviewer reads all of it.

### 3. Draft

Create the stage note from its template in the feature folder, keeping every section the template has. Fill in what the stage's reference describes. Use the IDs and links from `references/conventions.md` exactly, because the trace check parses them.

Use only what earlier stages established. If you find you need a task that stage 2 doesn't have, or content that stage 3 doesn't have, don't invent it here. List it as an open question, and tell the user that the earlier stage would need reopening.

### 4. Cut

Apply the cutting rule:

> An item is visible by default only if it serves a primary-role task that is frequent or critical. An item that serves only secondary roles, or only rare tasks, moves to a secondary view. An item that serves no task is removed, unless someone names the task it serves; then that task goes into stage 2 first.

The rule bites hardest in stage 3, but every stage has things to cut: roles, tasks, groupings, flows.

When the rule ties (two items, tasks of the same weight, room for one), a product principle decides, and the reason cites it: `[[UX Principles#P1\|P1]]`. If no principle decides it, say it's a judgment call, so the reviewer looks at it. Never write a principle to justify a cut, and never mark one Adopted: the team adopts principles together. See `references/principles.md`. Every stage note ends with a Removed / deferred table: item, decision, reason, and what would make you revisit it. A cut with no reason looks arbitrary and gets quietly undone in visual design. A cut with a reason and a "revisit if" can be argued with on evidence.

Be willing to cut. The failure this process exists to fix is keeping everything. If a reviewer would expect an item to be defended and you can't name its task, it goes.

### 5. Check

Run the trace check on the folder, and the formatting check on each note you wrote:

```bash
uv run "<skill-dir>/../../scripts/trace_check.py" "<feature folder>"
uv run "<skill-dir>/../../scripts/check_md_format.py" "<feature folder>"/*.md
```

Both scripts are in the plugin's shared `scripts/` folder, the same copies `axiom-design:design-docs` and `axiom-design:ux-flow-trace-check` use. `uv run` works the same on Windows and macOS, and the scripts need only the standard library.

In a v2 vault, pass the design folder (`50-designs/{slug}`) to the trace check, and also lint the vault. Use the plugin's copy of the script, never the vault's own `_meta/scripts/vault.py`, which may be older:

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" lint
```

Fix every error before proposing. Warnings are fine only if the note explains them. Paste the trace summary into the hub's Trace check section, with the date.

### 6. Propose and stop

Fill in the note's **Review this** block: what the stage decided, the one or two choices most likely to be disputed, the Low-confidence assumptions that would change a decision, and the reviewer's own calls (judgment calls, cuts resting on candidate principles). Reviewers read the note in Obsidian, not this chat, so the summary belongs in the note.

Set the note to Proposed in all three places: the `status:` property, the `status/proposed` tag, and the `**Status:**` line. Add a Status History row, and update the hub's Stages table and Simplification so far table. In a v2 vault, status is the `status` property only, and the history is one row in the design's log (see `references/vault-v2.md`).

Then hand it to the user: repeat the Review this block, and link the note's Gate section.

Then **stop**, and wait for the user's verdict.

## Approval

Treat a stage as approved only when the user says so about that stage: "approved", "accept stage 3", "looks good, go on". Then:

- set `status: Accepted`, the `status/accepted` tag, and the `**Status:**` line
- set `approved_by` to the person who approved it and `approved_on` to the date
- tick the Gate checklist, add a Status History row, and update the hub's Stages table
- move on to the next stage's interview

In a v2 vault the first and third bullets are: set `status: accepted` in the property only, and add one row to the design's log in place of the Status History row.

**Never approve a stage yourself.** If the user asks for an end-to-end test run without stopping ("run all six, answer your own questions"), do it, but set `approved_by: "Simulated (…)"` and say plainly in the hub that nobody reviewed it. Otherwise a test run reads as decided work.

If the user asks for changes, make them, rerun the check, and propose again.

**Reopening.** If an Accepted stage has to change, because a later stage found a missing task or a reviewer changed their mind, set it back to Proposed and make the change. Every later stage that depends on it goes back to Proposed too, and needs approving again. Tell the user which stages that is.

## After stage 6

Once the brief is Accepted:

- Set the hub to Accepted. In a v2 vault, the rest of this list is replaced by the Handoff and Principles sections of `references/vault-v2.md`: there is no `_ux/` companion and no product-wide principles note.
- The brief's Handoff section holds the Claude Design planning prompt. In a vault with `Designs/_ux/` companions, the brief becomes a new U entry in the related design's companion. That's an edit to an existing note, so show the user the entry and ask before writing it.
- The brief's Beyond this feature section lists decisions that would apply to other screens. Offer to add the global ones to `UX/UX Principles.md` as candidates. That's an edit to an existing note, so show the entries and ask first. If there's no principles note and there are two or more global decisions, offer to start one from `ux-principles-template.md`.
- Suggest next steps from `references/handoffs.md`: building the screens from the prompt, success metrics, or a critique of the built screens against the brief's Do not show list.

## Things that undo the process

- **Drafting several stages at once.** Each one would be built on unreviewed guesses. The exception is an explicit test run, marked simulated.
- **Adding content in stages 4 to 6** that stage 3 didn't inventory. That's how complexity comes back. Send it through stage 3.
- **Naming groups after the data model** (by system, by table, by entity) rather than the task. See `references/stage-4-ia.md`.
- **Overwriting or editing existing notes or templates** other than this feature's own stage notes and hub without asking. Propose the change instead.
- **Inventing or adopting principles on your own.** Principles nobody agreed to give a cut false authority.
- **Drawing screens or choosing visual styles.** The brief says what and for whom; visual design decides how.

## Files in this skill

- `assets/templates/`: the hub, the six stage templates and the principles template. These are the only copies; the vault keeps none.
- `references/conventions.md`: IDs, links, frontmatter, status, naming, formatting
- `references/vault-v2.md`: where notes live, names, properties, status, and principles in a schema v2 vault
- `references/stage-1-roles.md` … `stage-6-brief.md`: what each stage must decide, a question bank, and common mistakes
- `references/principles.md`: what a product principle is, who adopts it, and how a stage uses one
- `references/handoffs.md`: where other UX and design skills fit, and when to hand off
- `<skill-dir>/../../scripts/trace_check.py`: the traceability and cutting-rule check (also run by the `axiom-design:ux-flow-trace-check` skill)
- `<skill-dir>/../../scripts/check_md_format.py`: the vault's Markdown formatting check (shared with `axiom-design:design-docs`)
- `<skill-dir>/../../scripts/ux_flow_note.py`: writes the UX hub or a stage note in a v2 vault, from the templates above
- `<skill-dir>/../../scripts/find_vault.py` and `vault.py`: find the vault and its layout, and lint a v2 vault (shared with the other `axiom-design` skills)
