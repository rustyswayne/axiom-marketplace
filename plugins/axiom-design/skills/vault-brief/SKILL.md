---
name: vault-brief
description: "Write a short brief of a project, a design, or an area for a named audience (executives, a product manager, developers, operations and support, or end users) from a schema v2 design vault, using each note's one-sentence summary and TL;DR so that no whole note has to be read. Use when: someone asks where a project or design stands, wants a status summary, an executive summary, a handover for another team, a what-changed note for users, or a briefing before a meeting or review. Activates for brief, executive summary, status summary, where do things stand, summarize the design for, handover, briefing for the review. Not for rewriting an existing text to the team's style (axiom-comms:comms)."
---

# Vault brief

Write a brief for one audience from the layers every note in a v2 vault already has: the one-sentence `summary`, then the `## TL;DR`, then the body. Each audience needs a different depth, so the brief reads only as deep as that audience needs.

## 1. Find the vault

Paths that start with `../../` are relative to this skill's folder. Call scripts by their absolute path from the current working folder, and do not `cd` into the skill.

```bash
uv run "../../scripts/find_vault.py"   # add --start "<folder>" when the user names the vault folder
```

It must print `layout: v2`. A legacy vault has no summaries or TL;DRs to build from; say so and stop. On exit 3 or 4, offer `axiom-design:vault-init`. Exit 2 means `.teamwork/project.json` has a `vault` entry that cannot be used: show the message, and keep only `name` (and `setting`) there.

## 2. Settle the audience and the scope

Ask only if the request does not say. One brief has one audience.

| Audience | Wants to know | Reads | Length |
|---|---|---|---|
| Executive | Is it on track, what is at risk, what needs a decision | Summaries of the charter, designs, and decisions, plus the high risks | 200 words or fewer |
| Product manager | What is decided, what is open, what changed | Summaries and TL;DRs of designs, requirements, changes, and risks | 400 words or fewer |
| Developer | What to build and what constrains it | TL;DRs, then the body of the parts in scope | As long as the work needs |
| Operations and support | What will run, how it fails, who to call | TL;DRs of designs, and the runbooks | As long as the work needs |
| End user | What they can now do, and what changed for them | The TL;DR of the design, in their words | A few lines per feature |

The scope is the whole project, one design (its hub and parts), or one area (a tag such as `area/export`).

## 3. Read only the layers the audience needs

```bash
V="../../scripts/vault.py"
uv run "$V" "<vault>" brief --type project,design,decision          # summaries only
uv run "$V" "<vault>" brief --type risk                             # each risk's line shows its likelihood and impact
uv run "$V" "<vault>" brief --type design,requirement,change,risk --level 1   # summaries and TL;DRs
uv run "$V" "<vault>" brief --note "{slug},{slug}.{part}" --level 1  # one design
uv run "$V" "<vault>" brief --tag area/export --level 1             # one area
```

- **Executive:** the first two commands. Keep the risks whose likelihood or impact is `high`.
- **Product manager:** the third command.
- **Developer:** the fourth command, then open the parts in scope and read their `## Design` and `## Acceptance` sections.
- **Operations and support:** `--type design,runbook --level 1`, then the runbooks in scope.
- **End user:** the fourth command for the one design.

Closed notes that are `dropped`, `superseded`, `retired`, or `deferred` are left out. Add `--all` only when the brief is about history.

Do not read further than the audience's row says. An executive brief built from note bodies is a different, longer document.

## 4. Write it

- **The first line is the answer:** where things stand, or the one thing the reader must decide.
- **Say what is decided and what is not.** A note's `status` tells you: `accepted` or `done` is decided, `proposed` or `draft` is not. Never present a proposal as a decision.
- **Rank what follows** by urgency, then impact. For an executive or a product manager, group it as Now, Next, Later.
- **Use the reader's words.** For an executive or an end user, leave out note names, IDs, and file names unless the reader will act on one.
- **Use the lexicon's terms,** and none of the words a term lists under `avoid`.
- **Stay inside the length** in the table. Cut detail, not the answer.

Write only what the notes say. Three things are reported, never filled in:

- a note with no `summary` or no TL;DR
- a number, date, or owner the notes do not give
- a risk with no likelihood or impact

List them at the end as gaps, with the note each belongs to.

## 5. Hand it over

Give the brief in your answer. Under it, in one or two lines, say which notes it was built from and list the gaps. A brief is generated from the vault each time, so do not save it as a vault note. If the reader wants a file, write it outside the vault, or where they say.

Change nothing in the vault. If the brief shows a note is out of date, say so and offer `axiom-design:design-docs` or `axiom-design:vault-lint`.

## Files in this skill

- `../../scripts/vault.py`: `brief` and `index` (shared with the other vault skills)
- `../../scripts/find_vault.py`: finds the vault
