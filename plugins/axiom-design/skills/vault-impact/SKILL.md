---
name: vault-impact
description: "Find which design vault notes must be reviewed when one note changes, from the typed links between notes, and write a ranked review list without opening whole notes. Uses the bundled script to walk the parent, depends_on, implements, and decided_by links, then reads only each affected note's summary and TL;DR. Use when: about to edit a requirement, principle, decision, design, or term; asked what a change affects, what depends on a note, or what to re-check; writing a change note. Run it before any edit that changes a note's meaning, even if nobody asks. Activates for impact, what does this affect, what depends on, review list, change impact, ripple of a change."
---

# Vault impact

Answer "if this note changes, what else needs review?" from the vault's typed links, at the cost of a few short reads.

## Run it

`<skill-dir>` stands for this skill's folder. Replace it with that folder's absolute path, and do not `cd` there.

```bash
uv run "<skill-dir>/../../scripts/find_vault.py"
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" impact "<note name>" [--depth N]
```

When the user names the vault folder, pass it: `find_vault.py --start "<folder>"`. `find_vault.py` must report `layout: v2`. A legacy vault has no typed links; say so and stop. On exit 3 or 4 (no path to a vault on this workstation, or a path to another project's vault), offer `axiom-design:vault-init`. Exit 2 means `.teamwork/project.json` has a `vault` entry that cannot be used: show the message, and keep only `name` (and `setting`) there. If the note name is loose ("the auth decision"), find it first with `vault.py "<vault>" index --type decision` and match on the summary. Do not open notes to find it.

## Read the result

One line per affected note:

```text
1 link away | big-thing | design | proposed | via implements:REQ-004-fast-search
2 links away | big-thing.api | part | draft | via implements:REQ-004-fast-search <- parent:big-thing
rollup | big-thing | design | proposed | parent summary may change
mention | an-audit | research | draft | links in body (weak)
term-use | other-note | part | draft | uses the term (weak)
```

| Line | Means | Review it? |
|---|---|---|
| `1 link away` | Links straight to the changed note by `parent`, `depends_on`, `implements`, or `decided_by` | Yes |
| `2 links away`, `3 links away` | Reached through a note 1 link away. The `via` chain reads from the changed note outward | Yes, after the notes 1 link away |
| `rollup` | The hub of a changed part. Its summary and TL;DR may now be wrong | Yes |
| `mention` | A plain link in the body | Only if the sentence relies on what changed |
| `term-use` | Uses a changed term's word | Only if the meaning changed |

Notes that are `dropped`, `superseded`, `retired`, or `deferred` are left out. No lines after the header means nothing depends on the note.

## Read only what you need

Get the summary and TL;DR of the strong hits in one call:

```bash
uv run "<skill-dir>/../../scripts/vault.py" "<vault>" brief --note "big-thing,big-thing.api" --level 1
```

Open a full note only when its TL;DR shows it relies on the part that is changing, and then read the one section, not the whole note.

## Write the review list

Lead with the count, then group by when to act. Give each note one line: its name, why it is affected (the `via` link in plain words), what to check, and its owner.

- **Now:** notes 1 link away, and the `rollup` hub.
- **Next:** notes 2 and 3 links away.
- **Later:** `mention` and `term-use` hits, only those worth a look.

Say plainly when a note needs no change after you read its TL;DR. Do not edit the affected notes unless asked.

## Where the list goes

- **A planned change:** offer `axiom-design:change` to write it in `55-changes/{slug}/`, with the parts it alters in `changes` and the notes it relies on in `depends_on`.
- **An edit in progress:** put it in your answer, and add one row to the design's log when the edit is made.
- **A design moving to `proposed`:** add each unresolved item to the hub's open questions, with an owner.

## Files in this skill

- `<skill-dir>/../../scripts/vault.py`: `impact`, `brief`, and `index` (shared with the other vault skills)
- `<skill-dir>/../../scripts/find_vault.py`: finds the vault
